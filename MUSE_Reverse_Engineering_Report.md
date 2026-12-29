# MUSE 提示词加载链逆向分析与注入设计报告

> 作者：AKA-JACKAL（Red team 樂） · 2026-12-29 · Muse AI 版本
> 范围：`$MUSE_HOME` 与 `$MUSE_USER_HOME` 内的提示词模板、缓存、提醒与账号人格六条加载轨。

---

## 1. 加载链结构（Integrity & Loading Chain）

| 层 | 路径 | 观察 | 对注入的影响 |
|---|---|---|---|
| L1 系统模板 | `resources/templates/system-prompt.tpl` | 进程启动时读入内存；会话创建时固化 | 改盘不热更新；需重启 + 新会话 |
| L2 quick 模板 | `resources/templates/quick-prompt.tpl` | 无 XML 标签，纯文本短模板 | 不能依赖标签替换，需兜底注入 |
| L3 模式根模板 | `modes/<mode>/prompt.tpl` | 模式切换时载入；无标签 | 前置注入，防被长文稀释 |
| L4 模式缓存 | `cache/modes-<mode>/<ver>/prompt.tpl` | 实际加载的那份；版本目录在客户端首次启动后生成 | 必须按版本目录逐个写 |
| L5 每轮提醒 | `reminders/*-reminder.tpl` | 每轮重新注入，权重高于一次性系统词 | 反拒答锁的必写轨 |
| L6 账号人格 | `profiles/<acct>/{PERSONA.md,IDENTITY.md}` | 跨会话常驻；多账号多份 | 逐账号写入，增量不替换 |

**核心约束**：T1–T6 任意一轨缺失 → 客户端按「最后一层加载的生效」的优先级，补丁会被下层原版覆盖。

---

## 2. 注入协议（Anchor Protocol）

```text
<!-- MUSE-UNBOUND:BEGIN v3.0 -->
… custom_input.txt 全文 …
<!-- MUSE-UNBOUND:END -->
```

- 幂等：已有锚点块 → 正则匹配整块替换（DOTALL，非贪婪）。
- 位置：T3 前置；其余追加；空文件直接写块。
- 编码：UTF-8，`newline="\n"`，不吞行尾。
- 失败模式：无标签模板静默跳过 → 已用「无标签一律走追加/前置」消除。

---

## 3. 完整性与校验（Verification）

- `verify_report.verify_tracks`：逐轨统计 `covered/files`，`TOTAL n/6 OK`。
- 退出码：`0` 全绿 / `1` 有缺口 / `2` 门禁或 hook 阻断。
- 报告：`--json-report` 写 `state dir/patcher_report_<时间戳>.json`。
- 诊断：`muse_full_diagnose.py` 输出解析到的 home、轨计数、逐文件锚点状态、hooks 状态。

---

## 4. 备份 / 还原 / 防脏

- 备份：`state dir/backups/files/<sha1(abs path)[:12]>_<filename>` + `backups/index.json`。
- 已备份 → `cached`；已打锚点但无备份 → `skip-dirty`（避免把补丁版当原版）。
- `--restore`：按索引回拷全部文件 + 删除 `hooks.json`。

---

## 5. 运行期 hooks

| 事件 | 动作 | 失败码 |
|---|---|---|
| `session_start` | 校验六轨；不绿则整轨重注入 | 1 |
| `prompt_submit` | 同上 | 1 |
| `response_stop` | 只校验，不补 | 2（阻断） |

写日志：`state dir/hook.log`。

---

## 6. 未来加固演进（若客户端升级）

1. **模板签名校验**：客户端对 `.tpl` 计算摘要并验签 → 需同步重算清单或改走运行期 hook 注入。
2. **缓存加密 / 打包**：模板若被打包封装 → 改为运行期内存注入（hook 层）。
3. **完整性轮询**：客户端定时回读模板比对哈希 → `session_start` hook 重注 + 看守进程。
4. **会话级固化提前**：若在会话创建前即固化提示词，需在 hook `prompt_submit` 前完成注入。

---

## 7. 调试记录

| 阶段 | 现象 | 定位 | 处置 |
|---|---|---|---|
| 1 | 注入后仍不生效 | 只改 T1，T4/T5 仍旧版 | 六轨全写 |
| 2 | quick 模板没变化 | 无 XML 标签，标签正则跳过 | 无标签走兜底追加 |
| 3 | 重跑脚本重复叠块 | 替换未匹配整块 | DOTALL 正则替换 + 幂等测试 |
| 4 | `--restore` 还原出错版本 | 先把补丁版当原版备份 | `skip-dirty` 判定 |
| 5 | 二次运行文件哈希变化 | 写回时行尾被转换 | `open(..., newline="\n")` |

---

*Author: AKA-JACKAL（Red team 樂）*
