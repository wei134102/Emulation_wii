# Emulation Wii

**任天堂 Wii 中文复古游戏前端** · **v0.8.8 测试版**

作者：**86年复古游戏厅** ｜ 本程序由 AI 主导编译，在作者的 Wii 实体机测试与反馈下迭代开发。

Emulation Wii 是面向普通 Wii 的 Homebrew 游戏库和模拟器启动前端。它将散落在不同目录中的合法自备 ROM 组织成统一的中文游戏列表，提供拼音搜索、封面、游戏资料、收藏以及街机兼容状态管理。每个平台由独立的模拟器核心运行，不需要依赖 WiiFlow Lite 或替换 Wii 的系统菜单。

> 当前是开发测试版本，不是已经完成全部机种真机验证的正式发行版。项目不提供商业游戏 ROM、BIOS、游戏密钥、商业封面全集或可直接安装的 WAD；模拟器核心、资源和游戏需要按各自的来源及许可准备。

![v0.8.5 中文游戏库主界面](docs/images/library.png)

## 目录

- [功能特色](#功能特色)
- [界面和操作说明](#界面和操作说明)
- [安装与快速开始](#安装与快速开始)
- [支持的机种与核心](#支持的机种与核心)
- [SD 卡目录结构](#sd-卡目录结构)
- [游戏库、中文名和改版](#游戏库中文名和改版)
- [封面、主题和遮罩](#封面主题和遮罩)
- [退出游戏并返回前端](#退出游戏并返回前端)
- [核心替换、配置与存档](#核心替换配置与存档)
- [Windows 配套工具](#windows-配套工具)
- [编译、测试与开发](#编译测试与开发)
- [常见问题](#常见问题)
- [开源项目与版权声明](#开源项目与版权声明)

## 功能特色

- **中文游戏库：** 自定义中文标题、英文原名、拼音和拼音首字母搜索，无需在 Wii 上输入汉字；长标题在选中时滚动。
- **游戏浏览：** 按机种分类、左右翻页、单独的 MAME 与 FBNeo 街机标签、平台图标、封面预览、游戏资料分页。
- **游戏管理：** 收藏、最近游玩、仅看可玩游戏；街机游戏可手动标记为待测、可玩或有问题，标记会保存在 SD 卡。
- **扫描：** 首次扫描、按机种显示进度、自动扫描开关与手动重新扫描；缓存列表以减少开机时重复读取。
- **启动：** 统一启动独立 DOL，按机种或 ROM 路径选择核心；各分组不会被错误地合并为一个大核心。
- **Wii 特化：** 适配 640×480 界面、低内存封面纹理、按需加载图片、独立街机核心和经适配的 RGUI 中文菜单。
- **返回前端：** 可扫描并选择已安装的合法转发频道；支持的模拟器退出后尝试返回前端，恢复原来选中的游戏。
- **主题和遮罩：** 多套配色、复古馆平台图标、自定义主题适配；街机优先单游戏遮罩，缺失时用机种遮罩，不强制改变游戏原生比例。
- **手柄：** Wii Remote、Classic Controller、GameCube/NGC 手柄及 Wii Remote + Nunchuk；提供按键测试。
- **诊断：** 前端版本、启动/交接日志、分核心运行日志。发布测试报告时可以明确区分前端故障、ROM 文件问题和核心内存失败。

## 界面和操作说明

以下基础界面图片为 **v0.8.5 在 Dolphin 的实际界面截取**（0.8.6 保留原操作，新增主题截图见下文），不是概念图。主界面的样例标题、几何封面和游戏简介是专门用于文档的原创测试内容，不含商业游戏素材；MAME / FBNeo 截图仅展示标题和分类。

### 1. 主界面与游戏资料

![列表和封面](docs/images/library.png)

顶部按机种切换，左侧为列表，右侧只显示封面；最下方显示操作提示、当前筛选、作者及版本号。选中长标题时自动滚动；封面缺失时显示占位图，不影响启动。

按 **A** 进入选中游戏的详情；有资料时显示开发商、发行商、类别、发布日期、人数及多页简介。详情中再次按 A 启动游戏，方向键翻简介，B 返回。街机详情按 **2 / Y** 打开可玩状态标记。

![游戏资料分页](docs/images/details.png)

### 2. 中文名称与拼音搜索

列表按 **B** 打开屏幕键盘，使用方向键移动，A 输入字符，1 / X 清空，2 / Y 删除，B 返回。支持英文、ROM 短名、中文标题对应的拼音、首字母和别名。例如“圣火徽章”可用 SHHZ 或 SHENGHUOHUIZHANG 查找（标题或拼音索引存在时）。

![拼音/首字母搜索](docs/images/search.png)

### 3. MAME 与 FBNeo 独立标签

| MAME（含 M92 与 MAME2003-Plus 分组） | FBNeo（六类额外街机专核） |
| --- | --- |
| ![MAME 标签](docs/images/mame-tab.png) | ![FBNeo 标签](docs/images/fbneo-tab.png) |

PGM、彩京、CPS 和 Neo Geo 有各自标签；MAME 与 FBNeo 是两个独立分类。一个游戏出现在列表中只表示数据库/扫描识别到它，不代表其 ROM 完整，更不代表真机已经可玩。

### 4. 设置菜单

主列表按 **2 / Y** 进设置，左右翻页、上下选择、A 确认、B 返回。

| 第 1 页 | 第 2 页 |
| --- | --- |
| ![设置第一页](docs/images/settings.png) | ![设置第二页](docs/images/settings-page2.png) |

- 第一页：主题、游戏库扫描、返回频道、关于。
- 第二页：手柄设置、封面管理（只读检测）、游戏列表筛选（全部游戏 / 收藏 / 最近游玩 / 仅看可玩）。
- 关于页包含程序版本、作者及 AI 主导编译说明。

![关于](docs/images/about.png)

### 5. 手柄按键

| 操作 | Wii 直柄 | 经典手柄 | NGC 手柄 |
| --- | --- | --- | --- |
| 上下逐项 / 左右翻页 | 方向键 | 方向键或摇杆 | 方向键或摇杆 |
| 确认 / 返回 | A / B | A / B | A / B |
| 切换机种 | + / - | + / - | R / L |
| 收藏 / 取消收藏 | 1 | X | X |
| 设置 / 详情状态标记 | 2 | Y | Y |
| 退出前端 | HOME | HOME | START |

鸡腿柄组合支持摇杆移动、C 确认、Z 返回，可在手柄设置页实时查看按键。以上为**前端**操作，游戏内投币、开始、模拟器菜单和退出快捷键由实际核心及其手柄映射决定。

![手柄设置和实时测试](docs/images/controllers.png)

## 安装与快速开始

### 准备

1. 普通 Wii，已能通过 Homebrew Channel（HBC）运行 Homebrew。
2. 一张 Wii 可读取的 FAT32 SD 卡，预留足够空间；先备份已有游戏库、存档和配置。
3. 同版本前端文件、机种资源、兼容 Wii 的核心 DOL，以及你有权使用的 ROM / BIOS。
4. 可在 GitHub 仓库查看源码和构建说明。**不要把 GitHub 的 Source code.zip 或旧 0.7.0 测试包当成完整 0.8.6 可运行整合包。** 发布包需要以下文目录为准，并满足[第三方许可及发布清单](THIRD_PARTY_NOTICES.md)。

### 安装

1. 将准备好的发行/测试包中的 apps 目录合并到 SD 根目录，保留 apps/emulation_wii 的完整子目录。
2. 将合法自备游戏放入 sd:/roms/ 的对应机种文件夹（下文有映射）。
3. 在 HBC 选择 Emulation Wii。HBC 加载 boot.dol，后者负责启动固定的 frontend.dol。
4. 设置 → 游戏库扫描 → 立即扫描；已有码表的游戏仍需找到实际文件。扫描结束后返回列表。
5. 用 + / - 或 R / L 切换机种，A 查看资料，再按 A 启动。
6. 若想减少启动时间，可将自动扫描关闭；新增或移动 ROM 后手动重新扫描。
7. 首次建议选择一个小容量、已在对应核心确认过的游戏测试启动、按键、存档和退出。

没有安装 WAD 不影响从 HBC 启动。只有在需要退出游戏自动返回频道时才需要一个正确的已安装转发器；本项目前端不自动安装、修改或删除 Wii 系统频道。

## 支持的机种与核心

以下为 **v0.8.6 的目标目录与路由**。支持路由、识别文件、核心可启动、游戏流畅及正常退出分别是不同的验证层级。核心目录请保持英文名；游戏名称可以由中文标题数据库映射。

### 卡带机种

ROM 根目录为 sd:/roms/；核心根目录为 sd:/apps/emulation_wii/cores/，每个核心目录下放 boot.dol。

| 机种 | ROM 子目录 | 已识别扩展名 | 默认/现用核心目录及实现 |
| --- | --- | --- | --- |
| FC / NES | nes | .nes | fc（FCE Ultra GX） |
| SFC / SNES | snes | .sfc, .smc | sfc（Snes9x GX） |
| GBA | gba | .gba / .zip | gba（Visual Boy Advance GX） |
| Mega Drive | md | .md, .smd, .bin, .gen, .zip | md（Genesis Plus GX） |
| PC Engine / SuperGrafx | pce | .pce, .sgx, .zip | pce（Mednafen SuperGrafx） |
| Master System | sms | .sms, .zip | sms（Genesis Plus GX） |
| Game Gear | gg | .gg, .zip | gg（Genesis Plus GX） |
| Game Boy | gb | .gb, .dmg, .zip | gb（Gambatte） |
| Game Boy Color | gbc | .gbc, .cgb, .zip | gbc（Gambatte） |
| Sega 32X | s32x | .32x, .bin, .zip | s32x（PicoDrive） |
| Neo Geo Pocket | ngp | .ngp, .ngc, .zip | ngp（Mednafen NGP） |
| Atari Lynx | lynx | .lnx, .zip | lynx（Mednafen Lynx） |
| WonderSwan / Color | ws | .ws, .wsc, .zip | ws（Mednafen WonderSwan） |
| Virtual Boy | vb | .vb, .vboy, .zip | vb（Mednafen VB） |
| Famicom Disk System | fds | .fds, .zip | fds（FCEUmm；需要匹配的 BIOS） |

新加入的卡带核心来自已有 Wii 核心分发版本，已确认 DOL 结构及文件完整性，逐项真机性能、按键、存档与返回功能仍需验证。ZIP 是前端识别的文件类型，具体压缩/内含文件是否支持由核心决定。

**CD 平台暂保留核心目录** mega_cd、pce_cd、neo_cd、ps1；暂不扫描 CD 镜像、不提供 BIOS，也不宣传为已经完成的可玩机种。

### 街机机种及分组

| 标签/类别 | ROM 子目录 | 核心目录 |
| --- | --- | --- |
| PGM | pgm（兼容早期 pgm_batch_test） | fbneo_pgm |
| 彩京 Psikyo | psikyo | fbneo_psikyo |
| CPS-1 | cps/cps1 | fbneo_cps12 |
| CPS-2 | cps/cps2 | fbneo_cps12 |
| CPS-3 | cps/cps3 | fba_cps3（FBA2012 VM；FBNeo CPS3 为实验备选） |
| Neo Geo | neogeo | fbneo_neogeo（大容量游戏可按配置选择匹配的 VM 核心） |
| MAME M92 | mame2003（亦支持 mame2003/M92） | mame_m92 |
| MAME 2003-Plus | mame2003plus/CoreA 等 | mame_corea 等，按驱动清单分配 |
| FBNeo Konami | fbneo_other/konami | fbneo_konami |
| FBNeo Sega | fbneo_other/sega | fbneo_sega |
| FBNeo CAVE / Toaplan | fbneo_other/cave_toaplan | fbneo_cave_toaplan |
| FBNeo Taito / Data East | fbneo_other/taito_dataeast | fbneo_taito_dataeast |
| FBNeo Classic | fbneo_other/classic | fbneo_classic |
| FBNeo Other 90s | fbneo_other/other90s | fbneo_other90s |

MAME 2003-Plus 的目录：CoreA、CoreA2、CoreB、CoreB2、CoreC、CoreC2、CoreC3、CoreD、CoreD2、CoreE、CoreE2、CoreF、CoreF2、CoreG、CoreG2、CoreH。CoreG 在内部由 mame_coreg_1 和 mame_coreg_2 两个 DOL 承载，不需要在前端切出两个机种标签。路由依据随构建生成的驱动清单 mame-groups.tsv 和各核心 drivers.txt，不能将当代 MAME ROM 全集随意放入任意分组。

**街机 ROM 要点：**

- 保持原始 ZIP 短名（例如 kov.zip），不要直接把 ZIP 重命名成中文。按相应核心版本的 DAT 核对 ZIP 内部成员、CRC、大小、母版及 BIOS，而不是只看 ZIP 文件名。
- FBNeo 专核的基准为 v1.0.0.03，使用 [对应源码提交中的 Arcade DAT](https://github.com/libretro/FBNeo/blob/5c1e822e6e4436ac90d1fcd3848b783561b90393/dats/FinalBurn%20Neo%20%28ClrMame%20Pro%20XML%2C%20Arcade%20only%29.dat)。旧 FBA、MAME2003-Plus 与 FBNeo 的 ROM 集可能不同。
- BIOS 和父集根据核心要求与游戏同目录或放到相应系统目录，不把 BIOS 当作可启动游戏。**不要把 ZIP 全部解压，也不要把别的核心生成的缓存随意混用。**
- PGM2 和 CAVE CV1000 的高内存移植仍未在普通 Wii 证明可靠启动，暂未纳入正式可玩路由。并非下载对应 ROM 就能运行。
- 彩京 Gunbird 2 和 Strikers 1945 III 为已知高内存风险项目，近期保护版暂禁用遮罩，不把它们标为可玩。Neo Geo VM、CPS3 和其他大容量游戏需要按实际核心及日志判断。
- PGM、彩京、MAME、部分 CPS/Neo Geo 已有真机结果；六个新增 FBNeo 分组做过 Dolphin 抽样冷启动和测试，不能视为全量游戏通关。

[街机真机测试与兼容数据](data/arcade-test-results/README.md) · [卡带平台扩展记录](docs/CONSOLE-EXPANSION-zh.md)

## SD 卡目录结构

~~~text
SD:/
├─ apps/
│  └─ emulation_wii/
│     ├─ boot.dol                   # HBC 启动入口
│     ├─ frontend.dol               # 固定前端 DOL，转发器指向这里
│     ├─ icon.png
│     ├─ meta.xml
│     ├─ font.ttf                    # 按许可生成的中文子集字库
│     ├─ catalog.tsv                 # 中文名称、拼音等游戏目录
│     ├─ emulators.cfg               # 可选核心覆盖配置
│     ├─ mame-groups.tsv              # MAME 分组索引
│     ├─ covers/                     # 机种/相对 ROM 路径.gx
│     ├─ details/                    # 机种/相对 ROM 路径.ewd
│     ├─ themes/                     # 主题和机种图片
│     ├─ overlays/                   # 游戏/机种遮罩、扫描线
│     ├─ cores/
│     │  ├─ fc/boot.dol
│     │  ├─ sfc/boot.dol
│     │  ├─ fbneo_pgm/
│     │  │  ├─ boot.dol
│     │  │  ├─ retroarch.cfg
│     │  │  ├─ config/               # 按游戏/核心的覆盖
│     │  │  ├─ saves/
│     │  │  ├─ states/
│     │  │  └─ logs/
│     │  └─ ...                      # 其他独立核心
│     ├─ scan-cache-v2.tsv            # 运行产生的缓存
│     ├─ arcade-status.tsv            # 用户兼容状态
│     ├─ favorites.tsv / recent.tsv
│     ├─ resume.txt                   # 列表恢复信息
│     ├─ debug.enable                 # 可选空文件
│     └─ debug.log                    # 前端日志
├─ roms/
│  ├─ nes/
│  ├─ snes/
│  ├─ gba/
│  ├─ pgm/
│  ├─ psikyo/
│  ├─ cps/cps1/
│  ├─ cps/cps2/
│  ├─ cps/cps3/
│  ├─ neogeo/
│  ├─ mame2003/
│  ├─ mame2003plus/CoreA/
│  ├─ fbneo_other/konami/
│  └─ ...                           # 其余机种
└─ retroarch/system/                # 核心所需自备 BIOS、系统数据、samples
~~~

目录名、文件名及层级要匹配实际配置。旧测试入口目录、独立 HBC 测试包和本机盘符不是正式目录规范。不要随意覆盖整张卡或删除存档；更新时优先替换指定 DOL 或资源文件。

## 游戏库、中文名和改版

### 自动扫描与兼容状态

1. 把 ROM 放入规范目录。
2. 在 设置 → 游戏库扫描 → 立即扫描。扫描器按扩展名和街机驱动信息识别，显示各机种扫描进度；已知名称与自定义目录优先。
3. 关闭自动扫描后，通常直接读取已保存的缓存，适合大型游戏库。
4. 对街机游戏，进入 A 详情，按 2 / Y 打开标记菜单，上下选择，A 保存。绿色“可玩”、黄色“待测”、红色“有问题”。红色可能来自 ROM 集校验不匹配或已知问题，并非所有红色条目都经过实机；黄色也不表示一定不能玩。
5. 想只显示收藏或已标记可玩游戏，在设置第二页的 游戏列表 中切换筛选。

### 自定义中文名

目录由 catalog.tsv 提供，扫描新增文件时可依现有文件名和标题索引匹配。推荐在 Windows 端用导出工具生成，避免手工编辑错误。自定义目录采用 UTF-8（无 BOM）和 LF 换行；首行是 EMULATION_WII_V1。别名用竖线分隔。ROM 路径以 roms/ 为根，不要把 Windows 盘符写入 Wii 目录。补充中文标题或资料后，可用开放字体重新生成子集，避免缺字。

例如：

~~~text
sd:/roms/pgm/kov.zip
sd:/roms/pgm/hack_a/kov.zip
sd:/roms/pgm/hack_b/kov.zip
~~~

PGM 和彩京改版同名 ZIP 可以通过子目录区分，保留核心识别需要的短名。列表按相对路径区分状态、收藏、图片和详情；不同改版仍必须符合实际驱动支持的 ROM/CRC 规则。独立存档目录由配套工具准备，真机仍需验证不同改版互不覆盖。IPS 补丁与整包 ZIP 不同，需核心本身支持才可运行，当前不保证自动 IPS 加载。

详见 [街机同名 ZIP 版本管理](docs/ARCADE-VARIANTS-zh.md)。

## 封面、主题和遮罩

### 封面和资料

封面格式是预转换的 160×208 GX RGBA8 纹理，每张 133,120 字节。以 ROM 完整相对路径和扩展名为索引：

~~~text
roms/psikyo/dragnblz.zip
apps/emulation_wii/covers/psikyo/dragnblz.zip.gx
apps/emulation_wii/details/psikyo/dragnblz.zip.ewd
~~~

前端只按需加载少量纹理，不在 Wii 上实时批量解码 PNG/JPG。缺少或损坏的封面回退占位符；设置第二页的封面管理可检查覆盖率。封面转换可以通过 PC 工具导入合法自备图片、截图 ZIP 或 gamelist.xml。详见 [街机封面工具](docs/ARCADE-COVER-TOOL-zh.md)。

### 主题

设置 → 主题，选择并按 A 生效，想恢复原始界面时选择默认主题。经典典藏/复古馆方案提供统一平台图标和配色，自定义主题支持适配部分 EmulationStation XML 的颜色、背景等静态元素。

EmulationStation / ES-DE 的主题不是 Wii 程序原生格式。适配工具只处理已支持的元素并输出 Wii 纹理；SVG、动画、视频、脚本、复杂嵌套及任意布局等不会完整照搬。不要直接把原始主题全部拷入 SD 期待自动显示。

### v0.8.8：GBA ZIP ROM

- GBA 直接识别 .gba 与 gba/ 下的 .zip，ZIP 只接受一个 .gba 成员，现有字库、封面、子目录和选中记录仍按原文件路径工作。
- 前端只读 ZIP 目录和文件头，不解压 ROM；原有 VBA GX 3.0.7 负责实际加载。不混入街机 ZIP，损坏或含多 ROM 压缩包不加入 GBA 有效列表。
- 7z 实测会先进入 VBA GX 自身的文件选择菜单，本版暂不开放直接启动。
- Dolphin 已验证原始 .gba 和中文文件名 ZIP 从前端到 VBA GX 正常执行原创测试卡带；不需替换模拟器核心。

### v0.8.7：游戏库扫描、删除与筛选

- 重新扫描以 SD 卡上的实际 ROM 文件为准，去除已不存在、为空或不是普通文件的旧记录。保留现有游戏的中文名称和详细资料，刷新扫描缓存；读取失败保留上次列表。
- 选中游戏后按 A 进入资料，再按 1 / X 删除。两次确认默认取消，必须分别选中确认删除并按 A。只删除所选完整路径的 ROM，同步 catalog.tsv、扫描缓存、收藏、最近游玩及标记中的对应条目；不删除存档、封面、其他同名 ROM 或关联 BIOS。
- 设置第二页 → 游戏列表 → 隐藏有问题。仅隐藏红色问题标记，保留待测和可玩游戏。切换“全部游戏”可恢复显示。
- Dolphin 虚拟 SD 卡回归已通过，真机等待验证。

### v0.8.6：四套原创主题

新增 **霓虹街机、金龙贺岁、水墨山河、江湖武侠** 四套原创美术主题；设置 → 主题 → 左右翻页，第 2 页可选。原四套主题、原有用户选择和各机种图标均保留。四套主题分别使用复古游戏机/霓虹电路、红金祥龙祥云、青绿山水与孤舟、古装剑客盘竹剪影与电影暖色调。背景原画专门针对 Wii 字幕可读性、封面位置和安全边界设计，不含游戏商标、影视剧截图或演员肖像。

![四套主题的实际 Dolphin 界面对比](docs/images/themes/four-themes.png)

![主题菜单第 2 页](docs/images/themes/menu-page2.png)

每套为一个 320×240 的 EWT（约 300 KiB），运行时仅加载当前主题和一个现有平台图标。新增四个文件总计 1,228,912 字节；程序仍使用原 GX 绘制与封面缓存。Dolphin 已验证四套切换、默认主题回退及偏好保存，Wii 实机效果待验证。原创图形可按 [主题开发说明](docs/THEMES-zh.md) 从源码重新生成。

### 街机遮罩 Overlay

遮罩是模拟器运行画面上的边框/扫描线，不是前端封面。当前适配策略为**专属游戏遮罩优先，找不到则回退机种遮罩**，透明区域保留原生游戏比例，不通过修改游戏 viewport 强行塞进边框。当前边框主要针对 16:9 显示；4:3 电视或异常显示时应关闭遮罩验证。

核心的 retroarch.cfg 可指定全局默认遮罩；游戏级覆盖可放至该核心 config/ 下实际 RetroArch 库名目录内。例如：

~~~ini
input_overlay_enable = "true"
input_overlay = "sd:/apps/emulation_wii/overlays/arcade_480/automatic/example.cfg"
input_overlay_hide_in_menu = "true"
~~~

example.cfg 是示例路径，实际需存在对应合法图片/遮罩预设。不要修改游戏原生比例。遇到花屏、绿屏或大 ROM 内存不足，可先关闭遮罩（input_overlay_enable = "false"）再复测。旧 FBA VM 和现代 RetroArch 的菜单/遮罩实现不同，不能统一声称每个核心和每张图均已验证。

## 退出游戏并返回前端

1. 使用 HBC 启动正常；如需要转发频道，使用你自行制作或已经安装、确认可用的合法 Forwarder。
2. **转发器固定指向** sd:/apps/emulation_wii/frontend.dol（附属资源仍在同目录）；HBC 的 boot.dol 是 SD 入口。正常更新 frontend.dol 不需要再次制作 WAD。
3. 设置 → 返回频道，程序只读扫描已安装的候选频道，选择自己的 Emulation Wii 转发频道。不要选择无关系统频道；前端不会自动识别任意频道是否确实是转发器。
4. 打开返回开关。启动游戏时写入当前列表选择以及支持的回程目标。
5. 通过模拟器正常“退出/关闭程序”操作，已适配核心会尝试返回选定频道，并恢复游戏列表选中位置。若核心不识别回程机制，可能回到 HBC，此时重新打开前端即可恢复列表。

返回功能不是 IOS 或系统菜单修改，也不保证任意第三方 DOL 均遵循返回协议。已适配的 FC、SFC 和部分街机核心有真机回程记录；其他核心特别是后续手动更换的 DOL 应独立验证。在不确定兼容时关闭全局返回开关。参见 [返回机制开发记录](FRONTEND-SD-ENTRY.md)。

## 核心替换、配置与存档

所有正式核心建议放在 cores/<core>/boot.dol，系统目录、配置、即时存档和日志不要混为同一套全局文件。现代街机专核使用相互独立的 RetroArch 配置以及 saves / states / logs；有些旧版模拟器仍可能读取 sd:/retroarch，更新前先备份并确认该版本的实际路径。

前端可以选择自定义核心，在 apps/emulation_wii/emulators.cfg 添加例如：

~~~ini
# FC 全局使用另一个兼容 DOL
FC=sd:/apps/emulation_wii/cores/alternate_fc/boot.dol|split
# 单个 ROM 优先覆盖
ROM nes/FC Probe.nes=sd:/apps/emulation_wii/cores/alternate_fc/boot.dol|split
~~~

优先级：单游戏相对路径 > 机种 > 内置路线。

- split：目录和文件名分别传递；path：完整 ROM 路径；menu：不传 ROM，打开核心菜单。
- 使用兼容 Wii 的 DOL 与实际支持的启动参数。路径须在 sd:/apps/ 下，核心路径用英文、数字、下划线、连字符等兼容字符，配置 UTF-8。
- 对 Neo Geo 大容量 ROM，可以按已确认的 ROM 名与匹配的 VM 缓存、实际核心对单游戏设置覆盖；不要仅凭 ZIP 大小推断。
- 当前 DOL 加载器限制 **16 MiB 的 DOL 文件大小**，不是 ROM 上限；游戏运行内存受 Wii 的 MEM1 / MEM2、核心和资源需求限制，修改这个数不能扩大物理内存。
- 不同 ROM 版本或核心的即时存档不一定兼容。更新 DOL 前保留旧文件和现有存档，优先使用游戏内正常存档并测试。

## Windows 配套工具

本仓库的 tools/ 提供原始 Python 脚本，部分开发环境会构建 Windows GUI EXE。EXE 是本地生成文件，Git 仓库不保证已包含这些二进制。

| 工具 | 作用 |
| --- | --- |
| Library Exporter（tools/export_library.py） | 从 EmulationStation gamelist.xml 导出 FC/SFC/GBA 的名称、别名、资料、封面和子集字库 |
| Theme Adapter（tools/Theme-Adapter.cmd） | 将支持的 ES 静态主题元素适配 Wii |
| Arcade Cover Tool（tools/Arcade-Cover-Tool.cmd） | 扫描 ROM 根目录、预览图片匹配、转换封面、可下载公开截图源 |
| tools/import_gamelists.py + tools/subset_font.py | 命令行生成游戏目录、资料、封面与开放字体子集 |
| tools/prepare_arcade_variants.py | 为 PGM/彩京同名改版准备独立配置，默认预览 |
| tools/audit_arcade_rom.py | 查看 ZIP 压缩/展开数据大小，非完整 DAT/CRC 兼容校验 |

安装工具依赖：

~~~powershell
python -m pip install -r requirements-build.txt
~~~

封面工具选择 **ROM 父目录**（例如你自己的 SD 根目录下 roms），而不是强制把每个机种分开运行；选择已有图片/截图 ZIP 或 gamelist.xml，先扫描预览，再导出 Wii 封面。联网图源是提供截图的网站，不会下载 ROM，也不会上传 ROM。公共图源的使用权与再次分发权应分别确认。

命令示例（请替换为自己的实际路径，不依赖作者私人盘符）：

~~~powershell
python tools/arcade_cover_adapter.py --roms "X:/roms" --source "X:/OwnImages" --out build/arcade-covers
python tools/adapt_theme.py "X:/theme/nes/theme.xml" --root "X:/theme" --out build/theme-export
python tools/export_library.py --list 'nes=X:/library/nes/gamelist.xml' --out build/library-export --font "X:/fonts/LXGWWenKai-Regular.ttf" --font-license "X:/fonts/OFL.txt" --rom-root "X:/roms"
~~~

导出到独立目录，检查生成报告后再合并文件到 SD；不要覆盖其他机种的 catalog.tsv、字库与资源。具体工具可能仅支持部分机种和图片格式。

## 编译、测试与开发

### 源码结构

~~~text
source/       Wii 前端 C/PowerPC 汇编：列表、扫描、导航、启动、返回、日志
forwarder/    普通 HBC 启动入口（不是 WAD 安装器）
external/     GRRLIB / pypinyin 子模块，以及 HBC reload stub 及原许可
data/         示例库、标题/兼容数据、HBC 图标与元信息
tools/        构建、导出、字体、主题、遮罩和验证脚本
tests/        主机端单元测试、Dolphin 测试用例
docs/         使用与开发文档、界面截图、第三方许可证
build/, dist/ 本地生成目录（不提交）
~~~

### 构建环境

- devkitPro / devkitPPC、libogc、libfat、elf2dol；PPC portlibs 的 FreeType、libpng、JPEG、zlib、bzip2、Brotli 等。
- Python 3、Pillow、fontTools；pypinyin 子模块或指定的 pip 依赖。
- 支持的 Windows 编译环境及本机 gcc/clang（主机端测试），可用 Dolphin 进行隔离的虚拟 SD 测试。
- 使用 [霞鹜文楷](https://github.com/lxgw/LxgwWenKai) 等授权允许子集化的开放字库，必须保留 OFL 文本；生成修改后字体不要冒用保留名称。

~~~powershell
git clone --recurse-submodules https://github.com/wei134102/Emulation_wii.git
cd Emulation_wii
git submodule update --init --recursive
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
~~~

基础前端构建（示例/Demo，非完整街机整合版）：

~~~powershell
python tools/build_wii.py --devkitpro C:/devkitPro --font "X:/fonts/LXGWWenKai-Regular.ttf" --font-license "X:/fonts/OFL.txt"
~~~

当前 0.8.6 完整整合版在 tools/build_arcade_unified.py 与后续增量构建脚本中维护。需要先准备与目标版本对应的 SD staging 元数据、font.ttf / FONT-OFL.txt、mame-groups.tsv 与各 MAME drivers.txt；通过 tools/build_unified_mame_index.py 生成路由索引。构建脚本目前读取本地 SD READY/apps/emulation_wii，使用 C:/devkitPro。准备好这些依赖的开发环境可运行：

~~~powershell
python tools/build_arcade_unified.py
~~~

这不是完整可独立重现的公共发布流程：部分核心源代码位于单独的工程，增量链接脚本依赖前一版 object/ELF，现有本地 0.8.6 是经验证的分阶段重链接产物。源码仓库不会包含私人 SD 镜像、商业 ROM、已编译核心、旧测试产物。**新 checkout 的全量构建、配套核心完整对应源码发布以及许可证归档是正式发布前待办，不应声称已经做到一键复现全部核心。**

### 测试方法与提交问题

- 主机测试：python -m unittest discover -s tests -v。
- Dolphin：使用 tests/make_media_fixture.py 生成原创测试素材，使用 tests/run_media_dolphin.py 的 --dolphin、--fixture、--dol、--screenshots 参数，独立虚拟 SD 验证界面与启动，不使用实际 SD。
- 可参阅 [前端测试记录](docs/FRONTEND-A0-A1-RESULTS-zh.md)、[街机测试](docs/ARCADE-TEST-zh.md)、[RGUI 汉化](docs/ARCADE-RGUI-ZH-zh.md)。
- 实体 Wii 测试要记录游戏、核心、前端版本、操作及复现步骤。Dolphin 正常不等于 Wii 真机满速、无内存问题。

## 常见问题

| 问题 | 建议 |
| --- | --- |
| HBC 找不到前端 | 检查 FAT32、apps/emulation_wii/boot.dol、meta.xml 与文件夹名，前端 frontend.dol 必须存在。 |
| 新 ROM 不显示 | 检查规范机种/核心目录、文件扩展名、手动扫描开关，取消“仅看可玩/收藏”等筛选；街机需驱动索引匹配。 |
| 街机提示缺文件或 Driver 错误 | 使用对应核心版本 DAT 校验 ROM 成员、父集、BIOS，查看实际核心日志。ZIP 名相同不保证 ROM 集相同。 |
| DOL 不兼容 | 确认是 Wii 版 DOL、路径和参数正确、符合加载器结构及大小限制，不是 ROM 大小问题。 |
| 游戏黑屏/绿屏、内存不足 | 先关闭游戏遮罩和非必要调试显示；记录出错核心与 ROM；不要盲目提高内存上限或强行改比例。已知内存不足机种暂不承诺支持。 |
| 中文缺字 | 合并目录/资料后重新按实际需要的文字生成开放字体子集，保留已有字形及许可证。 |
| 退出回 HBC | 检查返回频道和全局开关；核心可能不支持回程。重新打开前端可恢复所选游戏，无需修改 Wii 系统。 |
| 游戏音频慢或闷 | 先确认 FPS 与实际核心；PGM 特化版本在 32 kHz 等条件下做过优化，但不要将一套音频设置强加给全部核心。 |
| 如何提供日志 | 新建 apps/emulation_wii/debug.enable 空文件，复现后读取 debug.log；另取对应 cores/<core>/logs/ 的最新日志。部分 Wii 日期不准确，应对照启动记录、ROM 名与版本。分享前删除个人路径和不必要信息。 |

## 开源项目与版权声明

Emulation Wii 的前端整合、Wii 机能适配和工程工具建立在许多社区项目的基础之上。**程序作者署名不代表拥有这些第三方模拟器、字体、图片或代码。**

- 前端直接引用：GRRLIB、PNGU、pypinyin、fail0verflow Homebrew Channel reload stub、devkitPro/libogc 及编译链接依赖、开放字体。
- 核心相关：RetroArch/libretro、FinalBurn Neo、FinalBurn Alpha 2012、MAME2003-Plus、FCE Ultra GX、Snes9x GX、VBA GX、Genesis Plus GX、Mednafen/Beetle、Gambatte、PicoDrive、FCEUmm 等。
- 设计和技术参考：EmulationStation/ES-DE、WiiFlow Lite、USB Loader GX。参考不等于复制或继承其全部代码。
- 游戏、商标、系统、封面、截图及 BIOS 的权利归各自权利人。本仓库不主张这些资源的所有权。

**本仓库的原创前端代码及原创前端构建工具采用 [GNU GPL v3 或更高版本](LICENSE)（`GPL-3.0-or-later`）。** 第三方代码、资源和独立启动的模拟器核心不因放在同一个 SD 卡目录里而改用这个许可。来源、实际用法、修改、原始许可和发布前检查见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。FBNeo、旧 FBA 和 MAME2003-Plus 各自的限制仍适用；不把它们统称为 GPL，也不将本仓库的许可视为对整合包的发行授权。

### 发展方向

继续完善真机兼容及返回机制、核心来源与对应源码、中文名称和资料数据库、封面管理、主题适配，以及 Wii 内存与性能优化。PGM2、CV1000 等实验以实际冷启动和真机结果为准。欢迎通过 GitHub Issues 提供可复现的错误报告，不要上传商业 ROM 或 BIOS。

[详细前端规划](docs/FRONTEND-ROADMAP-zh.md) · [功能路线图](docs/FRONTEND-FEATURES-PLAN-zh.md) · [原版早期开发记录](docs/HISTORY-0.7.0.md)
