# Wii 街机接入：PGM 与彩京（Psikyo）

## 本机盘点

- 独立 DOL 均在 `E:\code\wii\ok\1.9.6\`：`fbalpha2012_pgm_libretro_wii.dol`（3,791,936 字节）和 `fbalpha2012_psikyo_libretro_wii.dol`（3,771,168 字节）。这两个是能独立启动的 Wii RetroArch DOL，不是 Windows 核心。
- 对应 Wii 静态库在 `mame2003-plus-libretro-master/ok/`，源码在 `fbalpha2012_PGM_psikyo`，本地提交 `96cba10f`。同目录下的 MAME 分组不是这两个专用核心。
- DOL 都带常规启动参数区，能接内容目录和文件名；核心要求完整内容路径并自行读取 ZIP，前端不要解压整个 ROM。

## 接线与检查

1. 将两个本机 DOL 以原名放进 `sd:/apps/emulation_wii/cores/`。干净分发包不附核心、BIOS 或商业 ROM。
2. 保留 ZIP 的原始小写集合短名。PGM 用 `sd:/roms/pgm/`，彩京用 `sd:/roms/psikyo/`。依赖的父集或 BIOS 使用同一核心匹配的版本；PGM 的 BIOS ZIP 不当成游戏导入。
3. 导出工具选择 PGM 或 PSIKYO 的 gamelist.xml；若用命令行，用 `--list pgm=...` 或 `--list psikyo=...`。前端有独立平台页签。通过详细资料页的第二次 A 交给相应核心，不把 ZIP 读进前端内存。
4. 大包先运行 `python tools/audit_arcade_rom.py 路径.zip`，只读 ZIP 目录，不解压，报告压缩体积、解压总量和最大成员。不要把 ZIP 大小、解压大小或 Wii 的总 RAM 直接当作可玩的上限；核心内部还有图形展开、即时缓存和声音缓冲。
5. 这个源码分支已对 PGM 较大的精灵数据、部分较大的彩京图形启用分页，并使用约 1 MiB 页缓存。部分彩京游戏还能生成按游戏名区分的图形缓存。旧分页代码使用 Wii 内部临时目录；本项目不改变 Wii 权限，也不自行增大分页或修改系统。优先先在 Dolphin 核对驱动/ROM 集加载，再在 Wii 比较同一游戏的首次和二次启动。若核心报缺 ROM，先解决集合、父集或 BIOS 版本；若确认为内存不足，再评估只读图形分块和可重建 SD 缓存，不先盲目扩大内存配置。

前端测试只用无游戏数据的合成 ZIP。占用验收样本在 Windows 的桌面报告里可显示 96 MiB 解压规模，但这不是 Wii 大 ROM 成功运行的证据。

Dolphin 已确认两个页签都进入正确的 DOL 交接路径。负样本无有效游戏资产，交接后没有游戏可玩画面；不能据此确认核心兼容或真机高容量。测试盘保持 0.6.0 DOL，只添加 HBC 图标。

## 核心体积 A/B

用独立构建目录和原版 Wii SDK 重编两个专核，未改原核心，不发未经验证的 DOL。按 libretro 入口做局部链接；额外开启分节裁剪与默认一致。改用 -Os 后，PGM 的静态代码及数据合计从 1,235,672 到 1,076,323 字节，彩京从 1,406,804 到 1,227,507 字节；两者约省 13%。这只是核心静态可装载段估算，不是整个可执行文件、Wii 游戏峰值内存或帧率测量。实际需用同一款游戏比较首次与二次加载、画面/声音/帧率及内存；测试样本尚缺。

## 本机 ROM 样本

检查了用户指定的 D:/roms，使用 KOV（23,081,719 B ZIP，展开 63,045,632 B，另带本机 PGM BIOS ZIP）和 Gunbird 2（22,987,865 B ZIP，展开 64,487,424 B）。ZIP 完整性通过，按驱动清单比对的必需游戏成员均命中；Gunbird 2 缺的是可选 EEPROM。原始文件未改，未上传。Dolphin 的两个实样本都完成前端交接，但未出现可玩的画面。已在测试 SD 放两条独立 HBC 基线入口，保留 0.6.0 前端；等待分辨真机核心启动问题与前端交接问题。

## 旧中文 RetroArch DOL 的目录依赖

两个旧 DOL 都内置 RetroArch 前端，不需要另装完整前端才能作为独立 HBC 应用尝试启动。但二进制硬编码了 sd:/apps/retroarchCnFont/ZhBufFont13X13NoBlock_RGB5A3.dat；本机 WiiEmuHanhua/Release/apps/retroarchCnFont 里找到了对应字体和语言文件，只在本机测试卡及隔离样本补齐，不进发布包。彩京大游戏驱动从 RetroArch 的 System 目录读取 cache 子目录，源码会在找不到目录时主动退出。HBC 各测试入口自己的 retroarch.cfg 明确把 System 指向 sd:/retroarch/system，并开启日志。PGM 的 pgm.zip 仍与游戏 ZIP 同放，不移到 cache。未覆盖任何用户旧配置，也未要求安装频道或更改 Wii 权限。

## KOV 真机输入

用户确认原版 PGM DOL 在 HBC 直接启动 KOV 后能进入游戏，裸 Wii 遥控器投币还没通过。原 DOL 内置 Wiimote Controller（GX）映射已核对：Minus=Select（33），Plus=Start（32），Home=菜单（34）；PGM 驱动 P1 Coin 走 RetroPad Select，P1 Start 走 Start。若默认键无效，先通过 Home 和方向键区分检测／端口问题，再检查 P1 设备与游戏按键覆盖。已备好只给独立测试入口用的 P1 绑定片段；测试 SD 未挂载，尚未写卡。精简后的两个静态核心仍未装卡，不能把本次结果算作精简版通过。
