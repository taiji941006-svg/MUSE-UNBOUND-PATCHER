# README-macOS

## 安装

1. 先在访达双击一次 Muse AI 客户端并登录，然后完全退出（Command+Q）。
2. 在访达双击 `【一键开启】MUSE-UNBOUND.command`。
   - 首次如提示「无法打开」，右键 → 打开；或在终端执行：
     ```bash
     chmod +x "【一键开启】MUSE-UNBOUND.command" "【一键恢复】原版.command"
     ```
3. 重新打开客户端 → **新建会话**。

## 路径

- 默认探测 `/Applications/MuseAI.app/Contents/Resources`、`/Applications/Muse AI.app/Contents/Resources`。
- 自定义：`export MUSE_HOME=/path/to/muse_home`、`export MUSE_USER_HOME=/path/to/muse_user`。
- 状态目录：`~/Library/Application Support/MuseUnboundPatcher/`（备份与报告写在这里，不写项目目录）。

## 命令行

```bash
cd <本目录>
python3 muse_patch.py --auto
python3 muse_patch.py --verify
python3 muse_patch.py --restore
python3 muse_full_diagnose.py
python3 -m unittest tests.test_patcher -v
```

## 还原

双击 `【一键恢复】原版.command`（或 `python3 muse_patch.py --restore`）→ 重启客户端。

## 排障

- `MUSE_HOME not found`：客户端从未启动过，或安装位置不在候选路径 → 用 `--home` 指定。
- 六轨中某轨 `0/0`：该轨目录下没有匹配文件，核对上面的目录布局。
- 补丁没生效：先确认是**新建会话**，再跑 `python3 muse_patch.py --verify` 看矩阵。
