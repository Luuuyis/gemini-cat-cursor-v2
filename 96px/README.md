# Gemini 紫猫指针 v2 · 96px 大号版

> 还是这只紫猫，大一档。

96 大号把 64 档整套按 1.5× 重制为原生 96×96：32 格 → 3×3 实心像素，像素箭头与 3px 白描边保留，按 96px 档 1:1 显示。18 个文件与 64 档一一对应。

- **12 枚 `.ani` 逐帧动画**（共 144 帧）+ **6 枚 `.cur` 静态指针**，完整覆盖 17 个 Windows 角色。
- 方案名「Gemini紫猫指针 v2 · 96px 大号版」；`CursorBaseSize=96`、辅助功能档位 4。
- 安装根：`%LOCALAPPDATA%\GeminiCatCursorV2_96`。

## 预览

打开 [preview.html](./preview.html)（单文件、离线、可交互：悬停试 18 枚、逐帧看主指针、钉到舞台）。预览与实机一致：按 96px 档 1:1 显示。

静态总览：[preview.png](./preview.png)。

## 安装

解压后双击 [install.cmd](./install.cmd) 即可。它会：

- 把 18 个游标复制到 `%LOCALAPPDATA%\GeminiCatCursorV2_96\cursors`；
- 首次安装时把当前方案、17 个角色与指针大小备份到 `backup\previous.json`（已有备份不会覆盖）；
- 把 17 个角色指向新游标，并把指针大小设为 96 px（`CursorBaseSize=96`、辅助功能档位 4）。

只写当前用户，通常不需要管理员权限。如果鼠标看起来还是旧尺寸，注销并重新登录一次即可；想还原就双击 [uninstall.cmd](./uninstall.cmd)。

- **完整压缩包**：[GitHub Releases](/releases)（本仓库不提交 zip；请到 Releases 下载 `gemini-cat-cursor-v2-96px.zip`）
- **其他尺寸**：[48px 小号](../48px/README.md) · [64px 中号](../64px/README.md)

## 包内文件

```text
96px/
├─ install.cmd / uninstall.cmd
├─ preview.html / preview.png
├─ README.md
├─ cursors/       18 个原生 96×96 指针（12 枚 .ani + 6 枚 .cur）
└─ _src/          构建、预览、海报、校验与安装脚本
```

## 致谢

紫猫形象灵感来自开源项目 [Obsidian Prism](https://github.com/RMvdesi/obsidian-prism)（作者 RMvdesi，GPL-3.0）；v2 指针素材来自本项目最初使用的原稿套件。感谢开源社区。
