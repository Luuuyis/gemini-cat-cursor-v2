# Gemini 紫猫指针 v2 · 48px 小号版

> 还是这只紫猫，小一号。

48 小号把 18 个游标装进 48px 档，安装后由 Windows 平滑缩到 48px 显示。就是这只紫猫的小号尺寸。

- **12 枚 `.ani` 逐帧动画**（共 144 帧）+ **6 枚 `.cur` 静态指针**，完整覆盖 17 个 Windows 角色。
- 方案名「Gemini紫猫指针 v2 · 48px 小号版」；`CursorBaseSize=48`、辅助功能档位 2。
- 安装根：`%LOCALAPPDATA%\GeminiCatCursorV2_48`。

## 预览

打开 [preview.html](./preview.html)（单文件、离线、可交互：悬停试 18 枚、逐帧看主指针、钉到舞台）。大图 / 图鉴 / 动效卡用 64 原稿展示；悬停光标与 48px 小样是 48 档实机画面。

静态总览：[preview.png](./preview.png)。

## 安装

解压后双击 [install.cmd](./install.cmd) 即可。它会：

- 把 18 个游标复制到 `%LOCALAPPDATA%\GeminiCatCursorV2_48\cursors`；
- 首次安装时把当前方案、17 个角色与指针大小备份到 `backup\previous.json`（已有备份不会覆盖）；
- 把 17 个角色指向新游标，并把指针大小设为 48 px（`CursorBaseSize=48`、辅助功能档位 2）。

只写当前用户，通常不需要管理员权限。如果鼠标看起来还是旧尺寸，注销并重新登录一次即可；想还原就双击 [uninstall.cmd](./uninstall.cmd)。

- **完整压缩包**：[GitHub Releases](/releases)（本仓库不提交 zip；请到 Releases 下载 `gemini-cat-cursor-v2-48px.zip`）
- **其他尺寸**：[64px 中号](../64px/README.md) · [96px 大号](../96px/README.md)

## 包内文件

```text
48px/
├─ install.cmd / uninstall.cmd
├─ preview.html / preview.png
├─ README.md
├─ cursors/       18 个游标（12 枚 .ani + 6 枚 .cur）
└─ _src/          构建、预览、海报、校验与安装脚本
```

## 致谢

紫猫形象灵感来自开源项目 [Obsidian Prism](https://github.com/RMvdesi/obsidian-prism)（作者 RMvdesi，GPL-3.0）；v2 指针素材来自本项目最初使用的原稿套件。感谢开源社区。
