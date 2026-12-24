# 第三方来源、版权与发布清单

本文件是 Emulation Wii 的第三方组件台账，不是项目整体许可证。列出的原作者保留版权。项目作者 **86年复古游戏厅** 的署名仅表示本项目的前端、集成、Wii 适配、测试组织及工具开发工作，不涵盖第三方组件。程序由 AI 主导编译不改变第三方版权或许可条款。


## 项目许可适用范围

本仓库的原创前端代码及原创前端构建工具采用 [GNU GPL v3 或更高版本](LICENSE)（`GPL-3.0-or-later`）。以第三方源码、资源或数据为基础的文件及附带的独立模拟器核心，仍以其原始版权和许可为准；本声明不授予超出项目权利范围的许可。内容来源及需留存的声明见下文。


## 1. 直接引用、编译以及生成数据的来源

| 组件 / 作者 | 实际用途与仓库位置 | 来源和版本 | 许可原文 |
| --- | --- | --- | --- |
| GRRLIB Team | external/GRRLIB 子模块，GX 绘图、纹理、文字渲染；默认由源码编译 | [GRRLIB](https://github.com/GRRLIB/GRRLIB/tree/a426e6170cbd9a4a69851a705637d753a09f8294)，固定提交 a426e6170cbd9a4a69851a705637d753a09f8294 | MIT；[原文](docs/licenses/GRRLIB-MIT.txt) |
| PNGU，frontier | GRRLIB 所含 PNGU 图像模块，编译 GRRLIB/lib/pngu/pngu.c；保留源码头部作者署名 | [GRRLIB 中 PNGU](https://github.com/GRRLIB/GRRLIB/tree/a426e6170cbd9a4a69851a705637d753a09f8294/GRRLIB/lib/pngu) | 以子模块内文件原始条款为准；不得仅凭 GRRLIB 根许可推定所有子组件授权 |
| pypinyin，mozillazg、hotoo | external/pypinyin；tools/build_han_initials.py 生成拼音首字母表，目录和中文检索工具使用 | [python-pinyin](https://github.com/mozillazg/python-pinyin/tree/aab5e696eac5c3a92575a18521db28547c1476bb)，固定提交 aab5e696eac5c3a92575a18521db28547c1476bb | MIT；[原文](docs/licenses/pypinyin-MIT.txt) |
| Homebrew Channel reload stub，fail0verflow / Team Twiizers | external/hbc-reload-stub；source/return_handoff.c 调用回程 stub；只使用普通回程部分。config.h、ew-return.ld、构建工具为本地适配 | [hbc 上游](https://github.com/fail0verflow/hbc/tree/13305cfbe5db47eebc5e62aeed14f7adfbb83a5a/channel/channelapp/stub)；[项目内来源说明](external/hbc-reload-stub/ORIGIN.md) | GPL v2 或更高版本，见源码头与 [原文](external/hbc-reload-stub/COPYING) |
| devkitPro / libogc / libfat / wiiuse / bte | devkitPPC 交叉编译、Wii SDK、存储访问、手柄与音视频接口；未将整套 SDK 加入本仓库 | [devkitPro](https://devkitpro.org/)、[libogc](https://github.com/devkitPro/libogc)、[libfat](https://github.com/devkitPro/libfat) | 具体版本及各包 COPYING/许可证随 SDK 核实并保留；不为整个 SDK 指定统一许可 |
| FreeType、libpng、zlib、JPEG、bzip2、Brotli | 编译链接依赖，字体和图像处理 | [FreeType](https://freetype.org/)、[libpng](http://www.libpng.org/pub/png/libpng.html)、[zlib](https://zlib.net/)、[IJG](https://ijg.org/)、[bzip2](https://sourceware.org/bzip2/)、[Brotli](https://github.com/google/brotli) | 每个实际链接版本以 portlibs 的许可和源文件为准；需随二进制发布归档对应版权 |
| Pillow、fontTools | PC 工具的图片处理、字库子集化 | [Pillow](https://github.com/python-pillow/Pillow)、[fontTools](https://github.com/fonttools/fonttools)；requirements-build.txt 记录范围 | 各实际安装版本的许可证；源码方式使用时由用户安装 |
| LXGW WenKai / 霞鹜文楷，LXGW、Klee Project Authors | 中文 UI 字体，tools/subset_font.py 生成子集并重命名为 Emulation Wii UI；字体不作为商业资源打包 | [LXGW WenKai](https://github.com/lxgw/LxgwWenKai)；[原始字库许可](docs/licenses/LXGW-WenKai-OFL.txt) | SIL OFL 1.1，保留版权及保留字体名称条款 |
| Noto Sans SC、Adobe 等字形贡献者 | 某些新机种字形补充；tools/patch_expansion_font.py 及 tools/prepare_fbneo_cn_titles.py 记录变更 | [Noto CJK](https://github.com/notofonts/noto-cjk)，以本地实际字体元数据为准 | SIL OFL 1.1；发布时必须核对实际字体版本及原始许可、版权、保留名称，不能只用另一个字体的 OFL |

本仓库直接纳入 HBC reload stub，保留原始版权头、[COPYING](external/hbc-reload-stub/COPYING) 和 [ORIGIN.md](external/hbc-reload-stub/ORIGIN.md)。上游允许选择 GPL v2 或任何更高版本；与 GPLv3 前端结合时可选择 GPLv3（[GNU 兼容性说明](https://www.gnu.org/licenses/gpl-faq.html#v2v3Compatibility)），不改变 stub 原文件明示的授权。GRRLIB 和 pypinyin 的 MIT 许可可与 GPLv3 项目并用，但应保留各自版权和许可文本。发布包含 GPL 部分的构建产物时应按适用条款提供对应源码及所需构建脚本；这项兼容性说明不等于已审查 SDK、其他链接组件、资源或整个发布包。

## 2. 独立模拟器核心、Wii 移植和修改来源

核心独立以 DOL 启动，通常不在前端仓库内。以下记录当前开发所用源树和来源；列出的上游链接不是本地改动后的完整对应源代码下载链接。特别是来源于现成 Wii 分发版本的核心，二进制与具体源提交的映射尚不完整，暂不得宣称这些 DOL 的发布材料已齐全。

| 组件 | 使用/本地修改 | 上游及核对依据 | 许可 |
| --- | --- | --- | --- |
| RetroArch / libretro Team | Wii 静态前端；RGUI 简中与低内存字形、GX 遮罩、帧缓冲判空、核心隔离配置与返回接口。开发日志识别版本 1.22.2，确切原始提交仍待归档 | [RetroArch](https://github.com/libretro/RetroArch)、[libretro API](https://github.com/libretro/libretro-common) | GPL（本地 COPYING 为 GPL-3.0 文本；以具体文件许可为准）；[原文](docs/licenses/RetroArch-GPL-3.0.txt) |
| RetroArch Assets / RGUI 字库贡献者 | 现代街机核心的 RGUI 字形来源，参照 tools/prepare_rgui_chinese.py、tests/test_rgui_packed.py、docs/ARCADE-RGUI-ZH-zh.md；中文打包压缩表示不改变字库版权 | [官方 RGUI fonts](https://github.com/libretro/retroarch-assets/tree/master/rgui/font) | 按具体字体文件许可归档；待发布前补齐每个实际随 DOL 使用的字库原始许可 |
| FinalBurn Neo / FBNeo Team 及各 CPU、声音和驱动贡献者 | PGM、Psikyo、CPS-1/2、Neo Geo 和额外六组。Wii 分组编译、内存管理/分页实验、音视频优化、汉化界面、返回机制、打包配置。独立本地工程 FBNeo-PGM-Wii/FBNeo | [libretro/FBNeo](https://github.com/libretro/FBNeo/tree/5c1e822e6e4436ac90d1fcd3848b783561b90393)；本地 UPSTREAM-REVISION.txt 记录提交 5c1e822e6e4436ac90d1fcd3848b783561b90393 | 自定义 FBNeo 许可，含非商业、公开修改、保留完整许可、ROM 分发和捐助限制；[完整原文](docs/licenses/FBNeo-license.txt) |
| MAME 2003-Plus / Nicola Salmoria、MAME Team、Libretro 团队 | M92 与 17 个 MAME2003-Plus 分组；Wii 分组驱动、部分性能优化、返回、汉化和遮罩。独立工程 mame2003-plus-libretro；本地 fork 当前提交 d4b36973561f5b29092f53f4ee3a9232749fba2f（非每个 DOL 的构建证明） | [上游](https://github.com/libretro/mame2003-plus-libretro)、[本地 fork 对应远端](https://github.com/wei134102/mame2003-plus-libretro) | 经典 MAME 0.78 非商业许可及逐文件例外；[原文](docs/licenses/MAME2003-Plus-license.md) |
| FinalBurn Alpha 2012 Neo Geo / FB Alpha Team、Wiimpathy 等 | 旧 Neo Geo VM 方案及对应核心；非 FBNeo 原生核心；旧本地源树 fbalpha2012_neogeo | [Wiimpathy/fbalpha2012_neogeo](https://github.com/Wiimpathy/fbalpha2012_neogeo/tree/e43fa0989f98bc6596582736a59ea0fbf9e76923)（本地仓库 HEAD） | FB Alpha 自定义许可及 MAME 条款；[原文](docs/licenses/FBA2012-NeoGeo-license.txt) |
| FinalBurn Alpha 2012 CPS-3 / FB Alpha Team、Libretro 团队 | 旧 CPS-3 VM 默认路径；本地所核对参考源树 fbalpha2012_cps3 | [libretro/fbalpha2012_cps3](https://github.com/libretro/fbalpha2012_cps3/tree/57f8015c2e0cdebcf42d3add2c314bb7448f9421)（本地仓库 HEAD，不证明旧 VM DOL 精确来源） | FB Alpha 自定义许可；[原文](docs/licenses/FBA2012-CPS3-license.txt) |
| 其他 FBA2012 Wii 专核 | 历史 PGM/Psikyo 对比测试，音频、缓存、内存方案参考；单独源码，不将性能对比称为自主模拟器驱动 | [libretro/fbalpha2012](https://github.com/libretro/fbalpha2012)；旧本地分支 fbalpha2012_PGM_psikyo | 按实际源树各文件许可，后续复核对应版本后分发 |

FBNeo 原文明确限制出售、通过 FBNeo 谋求利润、为使用 FBNeo 的项目募捐等，要求公开源码修改，并原样附上完整许可。旧 FBA 与 MAME 有各自非商业等要求。**不要因源码可浏览就把它们概括为无条件开源或可商用。** 保留许可证和源码改动，不得从原始代码删除贡献者署名。对于核心独立 DOL，必须另行核对实际链接的前端、核心、附加库及资产许可证。

### 其他家用机/掌机核心

这些是前端外部程序/核心，而不是本仓库原创模拟器。FC/SFC/GBA 已有独立上游 release 参考，另外 12 种卡带及 4 种 CD-only DOL 来源于本地既有 Wii Homebrew 分发版。**旧 DOL 的确切源码提交/构建脚本、许可证原文和改动必须在公开二进制发行前逐一核实。** 列出官方项目供追溯，不以猜测执照取代原文。

| 核心 | 项目 |
| --- | --- |
| FCE Ultra GX (FC) | [dborth/fceugx](https://github.com/dborth/fceugx)，早期集成参考 4.0.6 |
| Snes9x GX (SFC) | [dborth/snes9xgx](https://github.com/dborth/snes9xgx)，早期集成参考 5.0.3 |
| Visual Boy Advance GX (GBA) | [dborth/vbagx](https://github.com/dborth/vbagx)，早期集成参考 3.0.7 |
| Genesis Plus GX (MD/SMS/GG/Mega CD) | [ekeeke/Genesis-Plus-GX](https://github.com/ekeeke/Genesis-Plus-GX) |
| Mednafen 与 libretro Beetle 分支 (PCE/NGP/Lynx/WS/VB/CD) | [Mednafen](https://mednafen.github.io/)、[Libretro 核心](https://github.com/libretro) |
| Gambatte (GB/GBC) | [libretro/gambatte-libretro](https://github.com/libretro/gambatte-libretro) |
| PicoDrive (32X) | [notaz/picodrive](https://github.com/notaz/picodrive) |
| FCEUmm (FDS) | [libretro/libretro-fceumm](https://github.com/libretro/libretro-fceumm) |
| NeoCD (Neo Geo CD) | [libretro/neocd_libretro](https://github.com/libretro/neocd_libretro) |
| PCSX ReARMed (PS1) | [libretro/pcsx_rearmed](https://github.com/libretro/pcsx_rearmed) |

## 3. 设计参考、目录数据、封面和主题

| 类型 | 来源与说明 |
| --- | --- |
| EmulationStation / ES-DE | [EmulationStation](https://github.com/Aloshi/EmulationStation)、[ES-DE](https://gitlab.com/es-de/emulationstation-de)：参考游戏库 gamelist.xml、主题导入方式、浏览体验。项目不是其原生 Wii 移植，也不承诺主题完整兼容。 |
| WiiFlow Lite、USB Loader GX | [WiiFlow Lite](https://github.com/Fledge68/WiiFlow_Lite)、[USB Loader GX](https://github.com/wiidev/usbloadergx)：在早期返回设计中阅读对比，记录在 FRONTEND-SD-ENTRY.md（WiiFlow Lite 04ebdbf5、USB Loader GX 464c500a）；实际直接归入本仓库的回程源代码是前述 HBC reload stub。 |
| 标题/驱动元数据 | FBNeo DAT、FBNeo PGM 合集的 support/command.dat、WiiFlow/自有列表及人工中文名称对照；详见 [PGM 导入来源](data/pgm-cn-import/README.md)。需要保留已知来源；来源不明的预制数据库不得默认为可再分发。 |
| 开放字体 | 字库资产由开源字体按所需文字生成；名称冲突和额外字形版权见上表。 |
| 游戏封面与街机遮罩 | 本地已有图片、WiiFlow/RetroArch 用户资产、公开图源与手工适配。来源和再分发许可因图而异；不因可下载而允许把其图片全集放入公开仓库。 |
| 公开截图来源 | [progetto-SNAPS](https://www.progettosnaps.net/snapshots/)：配套封面工具的可选图源；只处理用户有权使用的图像，不包含 ROM 下载。 |
| 本 README 图片 | 使用项目原有原创演示素材、示例文字和 Dolphin 0.8.5/0.8.6 实际 UI 截图；商业游戏仅在两个分类截图中出现标题，不含商业画面、封面或 ROM 数据。 |
| 原创主题图标/封面演示 | tools/theme_icons.py、tools/texture.py、tools/build_gallery_theme.py、tools/build_curated_themes.py 的程序化原创几何/插画内容；保留工程源码。实际用户自定义主题图像另按原作者许可。 |

任天堂、SEGA、SNK、CAPCOM 等商标及游戏版权均归各自权利人。本工程为非官方 Homebrew 项目，与任天堂、模拟器上游项目或游戏厂商无隶属或背书关系。

## 4. 完整许可证原文

本目录 [docs/licenses](docs/licenses/) 保存本次从实际源码树逐字节复制的许可证（非自行改写的摘要）：GRRLIB、pypinyin、HBC stub、RetroArch、FBNeo、MAME2003-Plus、FBA2012 Neo Geo、FBA2012 CPS3、LXGW WenKai。源码中单独许可证、版权头、字库许可及第三方组件例外仍必须保留。缺少或未核实的实际二进制对应许可证按下列清单补齐，而不是擅自赋予一个统一许可。

## 5. GitHub 发布前检查（尚未全部通过）

- [x] README 使用真实 v0.8.5 UI 截图和原创演示素材，文档明确非官方、测试版、非全量真机验证。
- [x] 本仓库直接引用的 HBC reload stub 已有原始头部、出处及 GPL 许可；GRRLIB/pypinyin 子模块和已核实的九份原始许可证已记录。
- [x] 已在仓库根目录声明原创前端代码及原创前端构建工具为 GPL-3.0-or-later，保留第三方原许可。具体发行物的核验仍按下列项目执行。
- [ ] 每个分发 DOL 都记录 SHA-256、实际源码提交、完整本地补丁/源码、编译工具链、选项、构建脚本、依赖许可和使用的字库许可。
- [ ] 发布独立工程（FBNeo、RetroArch Wii、MAME、其他改动核心）的对应修改源码，保证下载二进制的用户能获取所需源码；固定对应版本，不能只链接上游最新版。
- [ ] 核验旧插件核心的实际源码、版权及二进制分发权；未核验的核心不进入公开发行包。复查 FBNeo / FBA / MAME 非商业、捐助及其他条款。
- [ ] 核验所有标题数据库、字体、主题图像、遮罩、封面及截图的可公开分发权；只保留有明确来源和授权的素材。不能使用商业 ROM、BIOS、密钥或未经授权的游戏图包。
- [ ] 核验全新 checkout 的构建文档、MAME 生成索引和所有可公开的依赖。实际测试和本地整合不等同于公共一键构建。
- [ ] 检查 git diff / git status / git ls-files，确认私人本机路径、个人日志、SD 镜像、游戏存档、密钥、大型测试包、缓存及编译产物没有被意外提交。Git ignore 不会自动移除已跟踪的文件，必要时由作者审查。
- [ ] 再进行实际发布操作；本次只整理本地仓库文档，不提交、不推送、不发布任何二进制或游戏资源。
