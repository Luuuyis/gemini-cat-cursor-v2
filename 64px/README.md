# Gemini 紫猫指针 v2 · 64px 中号版

> 还是这只紫猫，原样。

64 中号把 32 格原稿按 2×2 实心像素落稿成原生 64×64，按 64px 档 1:1 显示。经典白描边像素箭头、原比例紫猫、全部帧序与配色保留。

- **12 枚 `.ani` 逐帧动画**（共 144 帧）+ **6 枚 `.cur` 静态指针**，完整覆盖 17 个 Windows 角色。
- 方案名「Gemini紫猫指针 v2 · 64px 中号版」；`CursorBaseSize=64`、辅助功能档位 3。
- 安装根：`%LOCALAPPDATA%\GeminiCatCursorV2_64`。

## 预览

打开 [preview.html](./preview.html)（单文件、离线、可交互：悬停试 18 枚、逐帧看主指针、钉到舞台）。预览与实机一致：按 64px 档 1:1 显示。

静态总览：[preview.png](./preview.png)。

## 安装

解压后双击 [install.cmd](./install.cmd) 即可。它会：

- 把 18 个游标复制到 `%LOCALAPPDATA%\GeminiCatCursorV2_64\cursors`；
- 首次安装时把当前方案、17 个角色与指针大小备份到 `backup\previous.json`（已有备份不会覆盖）；
- 把 17 个角色指向新游标，并把指针大小设为 64 px（`CursorBaseSize=64`、辅助功能档位 3）。

只写当前用户，通常不需要管理员权限。如果鼠标看起来还是旧尺寸，注销并重新登录一次即可；想还原就双击 [uninstall.cmd](./uninstall.cmd)。

- **完整压缩包**：[GitHub Releases](/releases)（本仓库不提交 zip；请到 Releases 下载 `gemini-cat-cursor-v2-64px.zip`）
- **其他尺寸**：[48px 小号](../48px/README.md) · [96px 大号](../96px/README.md)

## 包内文件

```text
64px/
├─ install.cmd / uninstall.cmd
├─ preview.html / preview.png
├─ README.md
├─ cursors/       18 个原生 64×64 指针（12 枚 .ani + 6 枚 .cur）
└─ _src/          构建、预览、海报、校验与安装脚本
```

## 致谢

紫猫形象灵感来自开源项目 [Obsidian Prism](https://github.com/RMvdesi/obsidian-prism)（作者 RMvdesi，GPL-3.0）；v2 指针素材来自本项目最初使用的原稿套件。感谢开源社区。
