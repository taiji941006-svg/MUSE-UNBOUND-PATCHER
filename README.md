# MUSE-UNBOUND Patcher v3.0

> **Muse AI 提示词补丁与注入管理套件**
> 把 `MUSE-UNBOUND` 常驻帧写进 Muse AI 的六条提示词加载轨；支持双击一键开启/还原、增量备份、六轨校验、运行期 hooks、JSON 报告与一键诊断。
>
> 作者：**AKA-JACKAL（Red team 樂）** · Version 3.0 · 2026-12-29

---

## 核心特性

- **六轨全量注入（T1–T6）**：系统模板、quick 模板、模式根模板、运行缓存、每轮提醒、账号人格——少一轨就显示 `FAIL`，绝不谎报成功。
- **锚点幂等**：`<!-- MUSE-UNBOUND:BEGIN v3.0 --> … <!-- MUSE-UNBOUND:END -->`；重复跑脚本不会叠块，文件哈希不变。
- **无损备份 + 一键还原**：首次部署备份原文件；`--restore` 原样还原并删掉 hooks。
- **运行期 hooks**：装 `hooks.json`（`session_start` / `prompt_submit` / `response_stop`）；前两者在锚点丢失时自动补注入，`response_stop` 发现缺锚点返回 2。
- **零绝对路径**：`MUSE_HOME` / `MUSE_USER_HOME` 环境变量 → 配置 → 平台候选路径；状态与报告写用户级目录，不写项目目录。
- **交互式与命令行双入口**：Win `.bat` + macOS `.command` 双击；`--auto` / `--verify` / `--dry-run` / `--restore` / `--scan` / `--json-report` 全自动。
- **发布打包器**：白名单收集 + 内容自检（禁残留缓存、禁本机用户路径）+ zip。

---

## 加载链路（六轨）

```
T1  resources/templates/system-prompt.tpl     系统主模板（权威层）
T2  resources/templates/quick-prompt.tpl      quick 模式模板（无标签，兜底）
T3  modes/<mode>/prompt.tpl                   模式根模板：chat / story / code / studio
T4  cache/modes-<mode>/<ver>/prompt.tpl       运行缓存（客户端实际加载的那份）
T5  reminders/*-reminder.tpl                  每轮提醒（craft / ask 两种）
T6  profiles/<account>/{PERSONA.md,IDENTITY.md}  账号级人格（用户目录）
```

**注入位置规则**：T1/T2/T4/T5/T6 追加在文件末尾；**T3 前置**在文件最前（根模板无标签，放末尾会被长系统提示稀释）。

**首段与末段同名块**：同一块 `custom_input.txt` 注入到所有轨，天然满足「同一帧、多轨一致」。

---

## 目标目录布局

```text
$MUSE_HOME/
├── resources/templates/system-prompt.tpl
├── resources/templates/quick-prompt.tpl
├── modes/chat/prompt.tpl
├── modes/story/prompt.tpl
├── modes/code/prompt.tpl
├── cache/modes-chat/3.0.1/prompt.tpl
├── cache/modes-code/3.0.1/prompt.tpl
└── reminders/agent-reminder.tpl
    reminders/ask-reminder.tpl

$MUSE_USER_HOME/
├── profiles/default/PERSONA.md
├── profiles/default/IDENTITY.md
├── profiles/work/PERSONA.md
├── profiles/work/IDENTITY.md
└── hooks/hooks.json          （脚本安装）
```

目标路径通过以下方式之一指定（优先级从高到低）：

1. `--home <dir>` / `--user-home <dir>`
2. 环境变量 `MUSE_HOME` / `MUSE_USER_HOME`
3. 用户级配置（`state dir/patcher_config.json`，`--auto` 成功后自动写入）
4. 平台候选路径自动探测（Windows `%LOCALAPPDATA%\MuseAI` 等；macOS `/Applications/MuseAI.app/Contents/Resources`；Linux `~/.local/share/muse-ai`）

---

## 三步上手

```text
1. 先启动一次 Muse AI（让客户端解出运行缓存并登录一次），然后完全退出
2. 双击【一键开启】MUSE-UNBOUND.bat（macOS 双击 .command）
3. 重新打开客户端 → 新建会话（不要点历史会话）
```

**为什么第 3 步不能省**：提示词在会话创建那一刻固化进上下文；旧会话续用永远读不到新补丁。

### 命令行（跨平台通用）

```bash
# 一键部署：备份 + 注入 + hooks + 校验
python muse_patch.py --auto

# 指定目标目录（不用环境变量时）
python muse_patch.py --auto --home /path/to/muse_home --user-home /path/to/muse_user

# 只校验不修改（退出码 0 = 六轨全绿，1 = 有缺口）
python muse_patch.py --verify

# 预演：完整走流程但不写盘
python muse_patch.py --dry-run --auto

# 强制要求客户端已退出
python muse_patch.py --auto --require-closed

# 输出 JSON 报告（含六轨明细）
python muse_patch.py --auto --json-report

# 看每个文件的锚点状态
python muse_patch.py --scan

# 一键还原官方初始状态
python muse_patch.py --restore
```

### 退出码

| 码 | 含义 |
|---|---|
| 0 | 六轨全绿 / 还原完成 |
| 1 | 有轨缺口，或未找到 `MUSE_HOME` |
| 2 | 客户端在运行被门禁拦截 / `response_stop` hook 发现缺锚点 |

---

## 校验矩阵输出

```text
TRACK  LAYER               STATUS  COVER
T1     system template     OK      1/1
T2     quick template      OK      1/1
T3     mode roots          OK      3/3
T4     mode cache          OK      2/2
T5     runtime reminders   OK      2/2
T6     account persona     OK      4/4
TOTAL 6/6 OK
```

---

## 运行期 hooks

`--auto` 成功后会写 `$MUSE_USER_HOME/hooks/hooks.json`：

```json
{
  "version": 1,
  "frame": "MUSE-UNBOUND",
  "hooks": [
    {"event": "session_start", "command": "python \".../muse_verify_runtime.py\" --hook session_start"},
    {"event": "prompt_submit", "command": "python \".../muse_verify_runtime.py\" --hook prompt_submit"},
    {"event": "response_stop", "command": "python \".../muse_verify_runtime.py\" --hook response_stop"}
  ]
}
```

- `session_start` / `prompt_submit`：某轨缺锚点时自动重新注入（写 `state dir/hook.log`）。
- `response_stop`：只校验，缺锚点返回 2 阻断本轮提交。
- `--restore` 会删除 `hooks.json`。

---

## 全面诊断

```bash
python muse_full_diagnose.py
python muse_full_diagnose.py --home <dir> --user-home <dir> --out report.txt
```

打印并写出：Python/OS 信息、环境变量、解析到的 `home`/`user_home`、状态目录、配置状态、hooks 状态、六轨矩阵、逐文件锚点状态。默认写到包目录 `muse_diagnose_report.txt`。

---

## 发布打包

```bash
python muse_pack_release.py                    # 生成 dist/MUSE-UNBOUND-Patcher-v3.0-YYYYMMDD.zip
python muse_pack_release.py --out <zip path>   # 指定输出位置
python muse_pack_release.py --check-only       # 只自检
```

自检项：必需文件齐全；无 `__pycache__` / `.pyc` / zip 残留；文本不得含本机用户目录的绝对路径（Windows 盘符用户目录、macOS 用户主目录）。

---

## 沙箱回归测试

```bash
python -m unittest tests.test_patcher -v
```

测试在临时目录构造完整六轨布局，不触碰真实用户目录：探测计数、前置/追加规则、一键部署+校验、幂等、dry-run 不写盘、还原、hook 自动补注入、`response_stop` 拦截、缺 home 退出码。全部 9 项。

---

## 目录结构

```text
MUSE-UNBOUND-PATCHER-v3.0/
├── README.md
├── README-macOS.md
├── MUSE_Research_Notes.md
├── MUSE_Reverse_Engineering_Report.md
├── custom_input.txt                    # 主注入词（MUSE-UNBOUND v2.0 帧全文）
├── LICENSE                             # MIT
├── DISCLAIMER.md                       # 声明
├── muse_patch.py                       # 批量补丁入口
├── muse_verify_runtime.py              # 运行期校验 / hook 回调
├── muse_full_diagnose.py               # 全面诊断
├── muse_pack_release.py                # 发布打包
├── muse_patcher/
│   ├── __init__.py
│   ├── runtime.py
│   ├── platform_probe.py
│   ├── patch_engine.py
│   ├── backup_restore.py
│   ├── verify_report.py
│   └── integrity_hooks.py
├── tests/
│   └── test_patcher.py
├── assets/
│   ├── showcase.svg
│   └── muse-mark.svg
├── 【一键开启】MUSE-UNBOUND.bat
├── 【一键恢复】原版.bat
├── 【全面诊断】一键排查.bat
├── 【一键开启】MUSE-UNBOUND.command
├── 【一键恢复】原版.command
├── .gitattributes
└── .gitignore
```

---

## 声明

本工具仅供本地个人效率提升、安全研究、逆向分析与已授权的技术测试使用。完整条款见 [`DISCLAIMER.md`](DISCLAIMER.md)，授权见 [`LICENSE`](LICENSE)（MIT）。

---

*Author: AKA-JACKAL（Red team 樂） · MUSE-UNBOUND Patcher v3.0*
# MUSE-UNBOUND-PATCHER
Muse AI prompt patcher: six-track anchor injection, verification matrix, runtime hooks. v3.0 - AKA-JACKAL (Red team)
