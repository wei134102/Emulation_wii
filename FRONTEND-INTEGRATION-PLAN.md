# Emulation Wii：平台入口、核心和中文游戏库

目标：玩家在 HBC 只打开 Emulation Wii，在平台页签找到中文游戏，A 看封面与详情，再按 A 启动。核心目录和 ZIP 短名不必暴露给普通玩家。保持现有 Wii 原生前端，独立测试入口继续保留。

## 当前已有
- 0.7.0 的 FC、SFC、GBA、PGM、彩京页签；按平台固定选择 Wii DOL。FC/SFC/GBA 的真机直启之前已验证。当前 PGM 前端仍指向旧 FBA2012 文件名，不是这次验证过的 FBNeo Batch。彩京不能因为有入口就宣称已通过。
- Windows Library Exporter 已支持把各平台的 gamelist.xml 与 UTF-8 aliases.tsv 合成 Wii 游戏目录、拼音/首字母索引和字体子集。游戏必须先进入 gamelist，aliases.tsv 用于覆盖显示信息，不负责加入文件。

## 入口、目录与默认启动器（0.8 建议）
| 平台 | SD ROM 根路径 | 启动器 |
| --- | --- | --- |
| FC | sd:/roms/nes/ | sd:/apps/fceugx/boot.dol |
| SFC | sd:/roms/snes/ | sd:/apps/snes9xgx/boot.dol |
| GBA | sd:/roms/gba/ | sd:/apps/vbagx/boot.dol |
| 街机 / PGM 一代 | sd:/roms/pgm/ | FBNeo PGM Batch，多 ROM 独立 Wii DOL |
| 街机 / 彩京 | sd:/roms/psikyo/ | 彩京专用 Wii DOL，待真机验收后作为稳定入口 |

当前 Batch 测试库 sd:/roms/pgm_batch_test/ 仍独立保留，可作为 PGM 的第二个可配置 ROM 来源验证，不搬动旧文件。首版配置优先在 Windows 管理器选择 SD ROM 来源，保存为安全相对路径；先不做 Wii 端全文路径编辑。FC/SFC/GBA 保持已有启动协议，街机逐个适配实际 DOL 参数和配置环境。

核心 ID 和平台分离。首版按平台默认核心，不根据 ZIP 扩展名猜核心，也不让每次启动都选核心。以后可加单游戏覆盖，有覆盖才用它，否则用平台默认；只从该平台已验证的核心选。FBA2012 作备用，不自动兜底；仅对已证明适配 ROM 集、能实际玩且手柄正常的游戏开放。缺核心、ROM、BIOS 或母版时保留选中项并给中文提示。退出先沿用已验证的 HBC 返回及重新进入后的选中恢复。

## 显示名与版本
- 游戏识别键：平台 + 相对 ROM 路径；街机数据库可同时存 ROM 短名与版本。ZIP 不重命名、不重新压缩；不要把 BIOS 当成游戏，不因显示名相同合并不同 ZIP。
- 名称优先级：用户 aliases.tsv 覆盖 > 整理的中文名称库 > gamelist/驱动原名 > 文件短名。支持繁简、英文、短名作搜索别名；PC 生成拼音和首字母。
- 示例：pgm / kov.zip → 三国战纪（V117）；pgm / kovplus.zip → 三国战纪 Plus（V119）；pgm / ddp2.zip → 怒首领蜂 II（世界版 V102）。同名不同地区在副标题中注明版本；默认显示主版，其他版本可在详情展开。题名和简介一起进入字体子集，导入不覆盖用户自定义名称。
- 优先整理已实测项目，156 个候选单独标为待验证，不能一键标为可玩。随测试更新状态。

## 施工顺序
1. 接通 FBNeo Batch 的前端直启：只测 KOV 已知可玩集，检查裸 Wii 手柄投币/开始、退出、选中项恢复；保留旧 HBC 入口作为回退。
2. 用三款候选验证从中文列表进入游戏、母版/BIOS 路径、日志；测试缺核心、缺 ROM 不黑屏。扩展 Windows 导入器直接扫描街机文件夹并用驱动表生成 gamelist，同时保留用户覆盖。
3. 按类似流程验证彩京，再加单游戏核心覆盖和版本折叠。封面、详情、中文和主题沿用现有资源流程。

### M92: curated arcade sets

Install the separate Wii MAME2003-Plus M92 app at
sd:/apps/ew_mame2003plus_m92/boot.dol. Place matching ZIPs directly in sd:/roms/mame2003/.
Accepted filenames: nbbatman.zip, hook.zip, uccops.zip, gunforc2.zip, inthunt.zip,
and rtypeleo.zip. If startup is using a saved list, open Settings
(2 / Y), enter ROM scanning and run Scan Now. The games appear in All and the
M92 tab. They are labeled pending hardware validation and is not covered by the
PGM / Psikyo status editor. Search by nbbatman, renzhebangqiu or rzbq.

Details A passes the stock Wii split arguments: the DOL path, actual ROM
folder sd:/roms/mame2003, and the selected filename. No other MAME ZIPs are
auto-added by this narrowly scoped integration.

### CN20: M92 return to the existing library channel
The default M92 Wii core receives the validated, selected installed channel
only when the global Return switch is enabled and the game selection was saved.
Wii RetroArch then asks IOS to open that title on normal Quit, after unloading
content and closing its log. No channel is installed or changed. Missing or
unavailable titles retain the normal exit. Launching the emulator directly from
HBC supplies no return argument; this intentionally behaves as before.
Custom emulator overrides still use the established callback when supported.

Keep sd:/apps/emulation_wii_channel_test/frontend.dol and
sd:/apps/ew_mame2003plus_m92/boot.dol together as a versioned pair. Existing
configs, logs, ROMs and the installed channel remain unchanged. The return
test is: open the library through the Wii forwarder, launch an M92 game that
is not the first in the list, then choose Quit RetroArch. Verify that the
library returns and the same game is selected. Dolphin verifies the standard
launch/exit and the missing-channel fallback; the installed-channel round
trip requires physical Wii verification.

## 大容量 SD 卡目录布局

正式的转发器指向 `sd:/apps/emulation_wii/frontend.dol`。Homebrew Channel 也可从同目录的 `boot.dol` 打开前端。测试目录 `emulation_wii_channel_test` 不再是新版入口，旧转发器需一次性改目标；不替换或安装 WAD。

默认启动路径：

| 平台 | 核心路径（相对于 `sd:/apps/emulation_wii/`） |
| --- | --- |
| FC | `cores/fc/boot.dol` |
| SFC | `cores/sfc/boot.dol` |
| GBA | `cores/gba/boot.dol` |
| PGM | `cores/fbneo_pgm/boot.dol` |
| 彩京 | `cores/fbneo_psikyo/boot.dol` |
| MAME M92 | `cores/mame_m92/boot.dol` |

ROM 路径仍是 `sd:/roms/`；现有 FBNeo 的 `sd:/retroarch/system` 保持原位置。RetroArch 核心的选项、存档、即时存档、配置和重映射按核心隔离。GX 模拟器的既有根目录数据（`fceugx/`、`snes9xgx/`、`vbagx/`）原地保留。MD 不在当前副本。17 组 MAME 2003-Plus 已按同一目录规范放入 `cores/mame_core*/`，每组的 DOL、配置和驱动清单独立。专用 M92 核心保持不变。

本机迁移顺序：`tools/build_sd_layout.py` 编译两个前端入口；`tools/relink_sd_layout_cores.py` 用现有静态库重链接三份街机加载器；`tools/stage_sd_layout.py` 复制并核验包；`tools/install_sd_layout_copy.ps1` 只调整仓库内的 `SD READY` 副本，旧目录移到同级 `SD READY.rollback-*`。

### MAME 2003-Plus 分组包
- `tools/relink_sd_mame_groups.py` 按已验证包的 17 份驱动清单重链接，不重新划分驱动。
- `tools/install_sd_mame_groups.py` 只往本机 `SD READY` 增加对应目录，不覆盖既有核心。
- `apps/emulation_wii/mame-groups.tsv` 记录每组 DOL、ROM 路径、样本和哈希。两个 CoreG 分组共用 `roms/mame2003plus/CoreG/`，用各自的 `drivers.txt` 区分。此次不复制 ROM。
- 分组包先完成目录迁移，尚未加入前端 ROM 扫描、启动分配或返回频道流程。原 M92 的入口、扫描和返回配置保持不变。
