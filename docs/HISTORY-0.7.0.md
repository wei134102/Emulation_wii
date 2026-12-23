# Emulation Wii

独立 Wii Homebrew 游戏库。支持导入 EmulationStation / ES-DE 列表，按中文名、拼音、首字母或别名找游戏。不依赖 WiiFlow Lite，不替换系统菜单，不包含 ROM。

## 0.7.0：实验性 PGM / 彩京路由

保留 FC、SFC、GBA；新增 PGM、彩京分类和两条独立 RetroArch Wii 核心路径，同时带 HBC 图标。核心放置、ZIP 检查和高容量待测项见 [街机接入说明](../ARCADE-NOTES.md)。

## Windows 一键导出游戏库

双击 `dist/Emulation-Wii-Library-Exporter.exe`。为 FC、SFC、GBA 选择已有的 `gamelist.xml`（至少一个），指定尚不存在的新导出目录；可选别名表、已经转换好的 `theme.ewt` 和 SD 的 `roms` 目录。工具内置 OFL 霞鹜文楷，按该库生成字库。

输出为 `apps/emulation_wii/` 下的目录、字库、封面、详情及可选主题。先看 `Export-Report.json`：列出打不开的封面、无法直启的 ROM 格式，以及启用 ROM 检查后找不到的文件。只有给出 ROM 根目录才会检查文件是否存在；此工具不下载资料，不复制 ROM，不写现有 SD 游戏库。

ROM 实际路径应匹配导出列表，例如 `roms/nes/<相对文件路径>`。把新的资源目录应用到已安装前端的 SD 卡前，先备份该卡现有的 `catalog.tsv`、`font.ttf`、`covers/` 和 `details/`；不要用合并旧目录的方式保留过期封面或简介。未选择主题时，工具不会导出主题，也不会改现有主题。

## 0.6.0：A 键详情页

- 从 EmulationStation 的 `gamelist.xml` 导入 `desc`（简介）、`developer`、`publisher`、`genre`、`releasedate`、`players`。导入器不翻译原文；用中文资料源会显示中文。
- 选中游戏按 A，详情显示资料、封面及简介。简介过长时用方向键翻页；B 返回，再按 A 启动。没有详情资料时保留原先的游戏基础信息，不影响筛选或启动。
- 详情文件跟随 ROM 的相对路径，Wii 只在打开详情时读取一份。旧 `catalog.tsv` 仍兼容。导出与字库命令：

    python tools/import_gamelists.py --list nes=/path/to/gamelist.xml --list snes=/path/to/snes.xml --list gba=/path/to/gba.xml --out export/apps/emulation_wii/catalog.tsv --covers export/apps/emulation_wii/covers --details export/apps/emulation_wii/details
    python tools/subset_font.py --font H:/fonts/LXGW-WenKai/LXGWWenKai-Regular.ttf --catalog export/apps/emulation_wii/catalog.tsv --details export/apps/emulation_wii/details --out export/apps/emulation_wii/font.ttf

将导出的 `catalog.tsv`、`font.ttf`、`covers/`、`details/` 一起复制到 SD 卡的 `apps/emulation_wii/`。建议导出到空目录，避免遗留已删除的封面和详情。换主题只需要替换该目录的 `theme.ewt`，再重新打开前端。

## 0.5.0：FC / SFC / GBA 直启

- GBA 使用原版 [Visual Boy Advance GX 3.0.7 Wii 版](https://github.com/dborth/vbagx/releases/tag/3.0.7)，放到 `sd:/apps/vbagx/boot.dol`。用 `--list gba=...` 导入目录，将未压缩 `.gba` 放到 `sd:/roms/gba/` 下相应路径。选游戏按两次 A 启动；FC / SFC 的目录和配置无需修改。
- Dolphin 已验证原版模拟器直启自制黄色测试画面。退出后若回到 HBC，手动重开前端可恢复选中项；不会自动跳回前端。GBA 已在 Wii 真机验证黄色测试画面。FC、SFC、GBA 的直启均已通过本轮真机验收。
- 首版不含商业 ROM。当前启动介质为 SD，支持 FC `.nes`、SFC `.sfc/.smc`、GBA `.gba`；USB、压缩包和其他平台不在这轮验收范围内。

## 0.4.0：接入 SFC

- 使用原版 [Snes9x GX 5.0.3 Wii 版](https://github.com/dborth/snes9xgx/releases/tag/5.0.3)，放到 `sd:/apps/snes9xgx/boot.dol`；前端把 ROM 所在目录和完整文件名分别传给模拟器。
- 用 `--list snes=...` 导入目录，将未压缩的 `.sfc` 或 `.smc` 放到 `sd:/roms/snes/` 下相应路径。选游戏按 A 查看详情，再按 A 启动。压缩包、USB 和 GBA 暂不支持。
- Dolphin 已用原版模拟器直启自制绿屏 ROM `SFC Green Probe.sfc`，虚拟 SD 读回了交接及选中项保存日志。Wii 真机确认 SFC 绿屏正常；SD 日志记录了启动前检查、选中项保存和交接给 Snes9x GX。FC 已在真机验证启动、退出到 HBC、重开恢复第二条游戏。

## 0.3.0：FC 启动试验版

- 用上游 [FCE Ultra GX 4.0.6 Wii 版](https://github.com/dborth/fceugx/releases/tag/4.0.6)，放到 `sd:/apps/fceugx/boot.dol`；这个仓库不打包模拟器。没有 WiiFlow 依赖。
- 游戏仍靠导入目录：例如 `nes/FC Probe.nes` 指向 `sd:/roms/nes/FC Probe.nes`，保持目录和文件名相同。只启用未压缩的 `.nes`，暂不接 USB、SFC、GBA 或游戏压缩包。若同目录另一条文件名包含这个完整文件名，前端会拒绝有歧义的启动。
- FC 上按 A 查看详情，再按 A 启动。演示目录只可浏览。若缺 ROM 或模拟器，界面报错并留在前端。
- 交接前记录 `HANDOFF`，并在 `resume.txt` 保存筛选、搜索项和游戏位置。退出后若回到 Homebrew Channel 等原加载器，重新打开前端可恢复选中项；自动跳回前端未实现。
- 可使用独立 FC 测试包在备用 SD 卡试验，避免覆盖个人目录。测试 ROM 是项目自生成的纯色画面，不包含商业游戏；包内也不包含模拟器。

验证结果：Dolphin 已从前端直进 FCE Ultra GX 4.0.6 的自制 `FC Probe.nes`，抓帧看到红褐色测试画面；用同一虚拟 SD 重新打开前端，恢复到了 FC 页签和原选中项。独立的双 DOL 小探针能读入目标，但没有可靠写出接收回执，仍是诊断工具，不作为通过的验证项。实机已确认 FC 启动，FCE Ultra GX 的 Exit 返回 HBC。手动重开后，SD 日志确认以保存的 ROM 路径命中选中项；真机测试包只有一条游戏，多条目的视觉恢复已在 Dolphin 验证。

## 0.2.2：可选诊断日志

在 SD 卡的 `apps/emulation_wii/` 放一个空文件 `debug.enable`（确认不带 `.txt` 扩展名）。启动后，同目录会生成 `debug.log`，每次运行接着写，最多 64 KiB；满了将日志移走再重试。移走开关文件后，下次启动不写日志。只记录程序步骤，不记录游戏名、文件名或搜索字串。

日志适合定位卡在 SD 挂载后的主题、目录／字体加载、首帧绘制或退出哪一步；在后续模拟器联动中还会加入启动前和交接后的记录。SD 未挂载或无法写入时不会有文件，不能仅凭没有日志判断程序是否启动。Dolphin 配置可写虚拟 SD 也可用此日志，真机仍需单独验证退出和存储设备兼容性。

## 0.2.1：按键修复

- 上下逐项，过屏幕边缘只滚动一行，到列表头尾停住；左右翻页。
- Wii 遥控器和经典手柄的 + 向后切平台、- 向前切平台；GC 手柄用 R / L。平台顺序为全部、FC、SFC、GBA，可循环。
- 点按只触发一次，长按不连发；不同手柄映射到同一动作时先合并，再判断是否新按下。

## 0.2.0：双栏界面、封面和主题

- 左边是游戏列表，右边预览当前封面，下方始终说明按键。页面为 640×480 逻辑画布，四边留出电视安全区；无视频或常驻动画。
- 方向键浏览（左右翻页），A 查看资料，B 搜索／返回，+/- 切 FC/SFC/GBA，HOME 退出。搜索时 1 清空，2 退格；GC 手柄用 R/L、Start、X、Y 对应。试试 `SED`、`SAIERDA`、`ZELDA`。屏幕键盘仅 A–Z、0–9。
- 六条内置演示记录；自制几何封面，无 ROM、无商用封面。缺图用占位，不影响浏览。
- 这一阶段先完成界面、控件和封面预览；FC 启动见上，SFC / GBA 待验证。见 [设计与验收计划](../UI-PLAN.md)。

## 安装和主题

将 `dist/Emulation-Wii-0.7.0-SD.zip` 解到 SD 根目录，通过已有的 Homebrew Channel 启动。Dolphin 可直接打开 `dist/apps/emulation_wii/boot.dol`。无需安装 WAD。

Windows 运行 `dist/Emulation-Wii-Theme-Adapter.exe`（或从源码双击 `tools/Theme-Adapter.cmd`，需要 Python 和 Pillow）。选目标 `theme.xml`，指定完整主题根目录和导出目录，点「一键导出 Wii 主题」。老版 ES 主题可以选例如 `nes/theme.xml`，而主题根目录选 NES 文件夹的上一级。导出 `apps/emulation_wii/theme.ewt`，可直接选 SD 根目录或稍后拷贝；重启前端生效。移走该文件可恢复默认主题。

支持基础视图的常见列表配色、选中条及有本地 PNG / JPG / WebP / BMP 路径的静态背景；转换时压暗背景和选中条以确保电视可读。支持基础变量和主题目录内相对 include。不会导入原布局、字体、SVG、动画、视频、主题变体及在线资源；复杂主题只转换能识别的部分。当前为一个主题覆盖所有机种。

    python tools/adapt_theme.py X:/theme/nes/theme.xml --root X:/theme --out X:/export

可选：用 PyInstaller 打包 Windows 独立程序。需安装带 Tcl/Tk 的 Windows Python。

    python -m pip install pyinstaller
    python -m PyInstaller --onefile --windowed --exclude-module numpy --name Emulation-Wii-Theme-Adapter --distpath dist --workpath build/theme-exe --specpath build tools/adapt_theme.py

## 导入自己的游戏和封面

指定各平台 `gamelist.xml`。可用 `data/aliases.tsv` 添加中文名、版本标签、译名与别名（用 `|` 分隔）。导入不会翻译标题，也不会复制或重命名 ROM。使用本地 `<image>`，没有该字段时尝试 `<thumbnail>`。建议每次导入到新的导出目录，避免旧封面遗留。

    python tools/import_gamelists.py --list nes=/path/to/gamelist.xml --list gba=/path/to/gba/gamelist.xml --aliases /path/to/aliases.tsv --out export/apps/emulation_wii/catalog.tsv --covers export/apps/emulation_wii/covers
    python tools/subset_font.py --font H:/fonts/LXGW-WenKai/LXGWWenKai-Regular.ttf --catalog export/apps/emulation_wii/catalog.tsv --out export/apps/emulation_wii/font.ttf

将 `catalog.tsv` 和 `font.ttf` 成对复制到 SD 的 `apps/emulation_wii/`，同时复制 `covers/` 和开源字体许可证。自定义目录或字库加载失败则回到内置演示。目录上限 12,000 条。每张封面约 130 KiB（约 127 MiB／千张），Wii 只常驻一张封面，不实时解码原图。

## 编译和测试

需要 devkitPro Wii 开发包（devkitPPC、libogc、elf2dol 及 PPC 版 FreeType/PNG/JPEG/zlib/bzip2/Brotli）、Python 和本机 gcc 或 clang。构建默认使用固定的 GRRLIB 源码，不改全局工具链；示例使用 OFL 霞鹜文楷子集。

    git submodule update --init --recursive
    python -m pip install -r requirements-build.txt
    python tools/build_wii.py --devkitpro C:/devkitPro --font H:/fonts/LXGW-WenKai/LXGWWenKai-Regular.ttf --font-license H:/fonts/LXGW-WenKai/OFL.txt
    python -m unittest discover -s tests -v

Windows + Dolphin 抓帧（使用隔离配置，使用 SD 样本的副本，不同步真实 SD）：

    python tests/make_smoke_sd.py
    pwsh -File tools/smoke_dolphin.ps1 -Dolphin E:/code/wii/Dolphin-x64/Dolphin.exe
    pwsh -File tools/smoke_dolphin.ps1 -Dolphin E:/code/wii/Dolphin-x64/Dolphin.exe -SdFolder build/ui-fixture/cover -Output Dolphin-theme
    pwsh -File tools/smoke_dolphin.ps1 -Dolphin E:/code/wii/Dolphin-x64/Dolphin.exe -SdFolder build/ui-fixture/missing -Output Dolphin-missing-cover

抓帧能验证 DOL 启动、渲染和 SD 数据读取，不替代交互或真机测试。

[PGM / 彩京测试汇总](../data/arcade-test-results/README.md)
