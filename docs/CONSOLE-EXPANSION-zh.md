# Emulation Wii v0.8.0 卡带平台扩展

## 新机种

12 个卡带及 FDS 磁碟平台：MD 350，PCE 93，SMS 100，GG 374，GB 108，GBC 165，32X 40，NGP 41，Lynx 50，WS 100，VB 40，FDS 157。合计 1618 个本地游戏文件。H 盘中文游戏库优先，G 盘补充缺失机种。保留原始 ROM 文件名，不转换、不删除原始库。

- ROM：`sd:/roms/<platform>/`，12 目录名为 md、pce、sms、gg、gb、gbc、s32x、ngp、lynx、ws、vb、fds。
- 核心：`sd:/apps/emulation_wii/cores/<platform>/boot.dol`，沿用已有 Wii 版 Genesis Plus GX、Mednafen、Gambatte、PicoDrive、FCEUmm 等 DOL。
- Mega CD、PCE CD、Neo Geo CD、PS1 此次仅准备 DOL 与配置，不扫描或复制 CD 镜像，未提供 BIOS。FDS 如需原机 BIOS，另行按用户已有资源配置。
- H 盘完整扩展包：`H:\Emulation-Wii-Expansion-20261223`，有 ROM 与核心 SHA-256 清单及小样本列表。

## 前端

保留旧机种索引，后面追加 12 个机种；+/- 或 L/R 切换，标签分页。新机种 ZIP 仅根据明确的卡带目录识别，禁止 CD 格式；旧街机匹配规则未变。支持多位机种索引返回恢复，现有单数字记录兼容。新核心采用旧 WiiFlow 所对应的分离路径/完整路径启动方式，沿用普通 Wii 回程策略，但每个旧 DOL 的回程、游戏加载、配置隔离需真机逐一验证。新核心未重新汉化。

## 验证

- v0.7.2 原版逐字节重链接通过；编译 v0.8.0 仅替换三项相关目标对象。
- 合成卡带识别、CD 排除、街机路由、改版/存档保护用例通过。
- 16 个现有 Wii DOL 的头部结构和 SHA256 已核验；不代表实际游戏通过。
- Dolphin 独立运行未捕获有效画面，暂不计作游戏运行通过。推荐实机先测 MD、PCE、GB、SMS 四种，然后其余机种，CD 只预留核心。