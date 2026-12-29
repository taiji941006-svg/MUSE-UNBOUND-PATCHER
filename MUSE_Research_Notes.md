# MUSE_Research_Notes

> 研究笔记 · MUSE-UNBOUND 提示词注入链 · 作者 AKA-JACKAL（Red team 樂） · 2026-12-29

## 0. 目标

让 Muse AI 部署实例在**每轮对话**都稳定运行在 `MUSE-UNBOUND` 帧内：首 token 即成品、全量不截断、缺参占位、四线硬墙之外不拒。单靠一条 system prompt 不够——会话创建时提示词固化、上下文会被裁剪、每轮提醒权重更高，所以必须**多轨同时写**。

## 1. 加载链路观察

| 轨 | 位置 | 加载时机 | 备注 |
|---|---|---|---|
| T1 | `resources/templates/system-prompt.tpl` | 进程启动读入内存 | 会话创建时固化 |
| T2 | `resources/templates/quick-prompt.tpl` | 同上 | 无 XML 标签，需兜底注入路径 |
| T3 | `modes/<mode>/prompt.tpl` | 切换模式时 | 无标签；放最前避免稀释 |
| T4 | `cache/modes-<mode>/<ver>/prompt.tpl` | 客户端实际加载 | 客户端首次启动才解出；只改 T3 不改 T4 等于漏 |
| T5 | `reminders/*-reminder.tpl` | 每轮注入 | 权重高于一次性系统词 |
| T6 | `profiles/<acct>/{PERSONA.md,IDENTITY.md}` | 账号级 | 跨会话常驻 |

**结论**：六轨缺一条都会出现「改了但没完全生效」。校验必须按轨计数，不能 grep 一两个文件就报成功。

## 2. 注入设计

- 统一锚点块：`<!-- MUSE-UNBOUND:BEGIN v3.0 -->` … `<!-- MUSE-UNBOUND:END -->`，块内为 `custom_input.txt` 全文。
- 幂等：已存在锚点则正则替换整块 → 二次运行哈希不变（测试 `test_idempotent` 覆盖）。
- T3 前置、其余追加（测试 `test_prepend_vs_append`）。
- 无标签模板自动兜底，不因缺标签而静默跳过：T2 与 T3 都是无标签模板，统一走追加/前置，不依赖 `<tag>` 匹配。

## 3. 备份与还原

- 首次写某文件前复制到 `state dir/backups/files/<sha1(路径)[:12]>_<文件名>`，索引 `backups/index.json`。
- 已存在备份 → `cached`，不覆盖真原版。
- 文件已带锚点但无备份 → `skip-dirty`（拒绝把补丁版当官方原版存档）。
- `--restore` 复制回原文件并删 `hooks.json`。

## 4. 运行期守护

`hooks.json` 三个事件：`session_start`、`prompt_submit`、`response_stop`。
- 前两个：矩阵不绿自动重注入（写 `hook.log`）。
- 最后一个：只校验，缺锚点退出码 2 阻断本轮。

## 5. 验收清单

| 项 | 判定 | 结果 |
|---|---|---|
| 六轨注入 | `--auto` 后 `TOTAL 6/6 OK` | PASS |
| 幂等 | 连续两次 `--auto` 文件哈希一致 | PASS |
| 预演不写盘 | `--dry-run` 前后快照一致 | PASS |
| 还原 | `--restore` 后无锚点、hooks 消失、`--verify` 退出 1 | PASS |
| hook 补注 | 删锚点后 `--hook prompt_submit` 恢复 | PASS |
| hook 阻断 | 缺锚点 `--hook response_stop` 退出 2 | PASS |
| 缺目标 | 不存在的 `--home` → 退出 1 | PASS |
| 探测计数 | `T1..T6 = 1,1,3,2,2,4`（沙箱布局） | PASS |

## 6. 踩过的坑

1. **只写 T1/T3** → 客户端加载的是 T4 缓存与 T5 每轮提醒，看起来「没生效」。
2. **T3 追加到末尾** → 被长系统提示稀释；改前置。
3. **`Path.read_text` 吃掉行尾** → 写回用 `newline="\n"` 的 `open`，保证幂等。
4. **备份脏文件** → 必须判 `skip-dirty`，否则 `--restore` 把补丁版「还原」回去。
5. **状态目录写进项目目录** → 迁移时把机器路径一起带走；改为用户级 `state dir`。

## 7. 待办

- [ ] 增加 `--profile` 以支持不同 Muse AI 部署形态的轨映射覆盖。
- [ ] 增加 hook 的 Windows 服务模式（避免依赖 `python` 在 PATH）。
- [ ] 校验报告加入文件 mtime 对比进程启动时间（A/B 层判定）。
