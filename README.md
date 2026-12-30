# Gemini 紫猫指针 v2 · 三档套件（48 / 64 / 96）

> 同一个紫猫，小一号、原样、大一档。

![Gemini 紫猫指针 v2 · 三档总览](./cover.png)

一套像素风 Windows 鼠标指针：**18 个指针文件、17 个系统角色、12 枚逐帧动画（144 帧）+ 6 枚静态指针**。同一套 32 格原稿，三种尺寸：**48 小号 / 64 中号 / 96 大号**。

## 三档

| 档位 | 做法 | 版本 | 目录 |
| --- | --- | --- | --- |
| **48px 小号** | 18 个游标装进 48px 档，Windows 平滑缩到 48px 显示 | v2 | [48px](./48px/) |
| **64px 中号** | 32 格按 2×2 实心像素落稿，原生 64×64 硬像素 | v2 | [64px](./64px/) |
| **96px 大号** | 64 档放大 1.5×，32 格 → 3×3 实心块，原生 96×96 硬像素 | v2 | [96px](./96px/) |

## 特点

- **经典像素箭头 + 白色贴纸描边 + 紫色猫**，三档同一套轮廓、配色、帧序与节奏。
- **12 枚逐帧动画**：主指针（眨眼、抖耳、抬头、摇尾）、歪头问号、小步巡游、猫饼小憩、猫耳工字、执笔猫、禁止猫、四向星标、仰头期待、指尖轻点、细图钉、紫猫全身，共 144 帧。
- **6 枚静态指针**：极简准星、四枚双头晶箭（上下 / 左右 / ↖↘ / ↗↙）、可选静态主指针。
- **17 个 Windows 角色全覆盖**：Arrow、Help、AppStarting、Wait、Crosshair、IBeam、NWPen、No、SizeNS、SizeWE、SizeNWSE、SizeNESW、SizeAll、UpArrow、Hand、Pin、Person。
- **每档附带离线交互预览**：悬停试用 18 枚指针、逐帧检视主指针、钉到舞台。

## 预览

- **48 小号**：[preview.html](./48px/preview.html) · [preview.png](./48px/preview.png) · [说明](./48px/README.md)
- **64 中号**：[preview.html](./64px/preview.html) · [preview.png](./64px/preview.png) · [说明](./64px/README.md)
- **96 大号**：[preview.html](./96px/preview.html) · [preview.png](./96px/preview.png) · [说明](./96px/README.md)

## 下载与安装

三档完整压缩包在 **[GitHub Releases](/releases)**：

- `gemini-cat-cursor-v2-48px.zip`
- `gemini-cat-cursor-v2-64px.zip`
- `gemini-cat-cursor-v2-96px.zip`

解压后双击 `install.cmd` 即可。它会：

- 把 18 个游标复制到 `%LOCALAPPDATA%\GeminiCatCursorV2_48` / `_64` / `_96`；
- 首次安装时把当前方案、17 个角色与指针大小备份到对应目录的 `backup\previous.json`（已有备份不会覆盖）；
- 把 17 个角色指向新游标，并把指针大小设为 48 / 64 / 96 px。

只写当前用户，通常不需要管理员权限。如果鼠标看起来还是旧尺寸，注销并重新登录一次即可；想还原就双击 `uninstall.cmd`。

> 三档各有独立安装根和首次备份；Windows 同时只用一个方案，切换档位后注销重登一次。

## 仓库结构

```text
gemini-cat-cursor-v2/
├─ README.md            项目介绍
├─ cover.png            三档总览海报
├─ CREDITS.md           致谢
├─ LICENSE              GPL-3.0
├─ 48px/                48 小号
├─ 64px/                64 中号
├─ 96px/                96 大号
└─ release/             本地暂存 zip（已 gitignore，上传到 Releases）
```

每个版本目录里都有：`cursors/`（18 个指针）、`_src/`（构建、预览、海报、校验、安装脚本）、`preview.html`、`preview.png`、`README.md`、`install.cmd`、`uninstall.cmd`。

## 致谢

紫猫形象的灵感来自开源项目 **[Obsidian Prism](https://github.com/RMvdesi/obsidian-prism)**（作者 RMvdesi，GPL-3.0）；v2 指针素材来自本项目最初使用的 v2 原稿套件。感谢开源社区的分享。

本项目以 **[GPL-3.0](./LICENSE)** 开源，欢迎自取、修改和分享，保留出处就好。更多见 [CREDITS.md](./CREDITS.md)。
