# FBNeo 在 Wii 上的增量评估

## 已核对
- Libretro 的 FBNeo 项目 Makefile 有独立 `platform=wii`，用 PowerPC 编译，目标是静态 `.a`，不是可直接放入 HBC 的 DOL。需要用 Wii 前端链接。当前没有验收二进制。
- Makefile 有通用 `SUBSET` 机制；在上游公开路径没有找到可直接选用的 `Makefile.pgm` 或 `Makefile.psikyo`。应先做 PGM 选择构建，不直接塞进全量街机驱动。
- 按旧 Wii 专核实际驱动表及新版对应机种源码的短名和工作标志：PGM 85 项对 206 项；彩京 33 对 39。新工作条目里，PGM 有 133 个旧表不识别的短名（含改名、地区、克隆等，不能按独立游戏数算）；彩京有 7 个，均为克隆或地区版本。扫描用户的 D:/roms，找到 28 个新增匹配 PGM 短名及 0 个新增彩京短名；没把文件名匹配当成 ZIP 兼容性。
- PGM2 与 PGM 要分开验收。文件放在名叫 pgm2 的目录不代表该游戏使用 PGM2 硬件。上游有独立 PGM2 源目录，不代表其 Wii 负载适合这轮。

## 建议执行顺序
1. 保留当前 KOV 原版 DOL，先完成 Wii 遥控器的投币开局基准。
2. 只构建 PGM 子集并链接 Wii RetroArch，独立 HBC 测试，不覆盖现用核心。
3. 用已启动的 KOV 回归，再从本地新增短名选 `drgw3`、`theglad` 做小样。按新版驱动清单校验 ROM，在 Wii 测首次加载、音画、手柄、退出；兼容和性能各自打勾。无需上传 ROM。
4. 仅把实测成功的条目交给 FBNeo PGM，其余继续原版。彩京优先解决 Gunbird 2 运行和缓存，净增收益较低。

源码：[Libretro FBNeo Makefile](https://github.com/libretro/FBNeo/blob/master/src/burner/libretro/Makefile)、[FinalBurn Neo 平台列表](https://github.com/finalburnneo/FBNeo/wiki/)。

## 第一版构建记录

解包并核实上游 Libretro FBNeo 快照 5c1e822e6e4436ac90d1fcd3848b783561b90393，使用本地 tools/Makefile.fbneo-pgm 与 build_fbneo_pgm.sh 编译。仅 PGM，关闭 7z、CHD 与动态重编译，保留 ZIP 的常规支持。把静态库链接到独立的 Wii RetroArch，DOL 为 10,041,632 B。Dolphin 日志确认读到了 KOV 及 BIOS，未看到稳定可玩的画面。测试 SD 新入口为 FBNeo PGM - Wiimote test；原版 KOV、彩京、Emulation Wii 都保留。真机用裸 Wii 遥控器验证减号投币、加号开始，未通过前不替换原核心。

## 黑屏诊断

真机 SD:/retroarch/logs/retroarch.log 的 FBNeo 5c1e822e 会话确认 KOV 与 PGM BIOS 已找到，报告 No missing files, proceeding，随后在驱动初始化附近停止。SD 的核心配置、系统目录、缓存和日志目录均已存在。在独立的 Dolphin 诊断 DOL 中复现：进入 BurnDrvInit，第一笔 67,108,864 字节（64 MiB）的分配返回 NULL，随后 28 MiB 分配成功。它不是 ROM 缺件或 ZIP 压缩体积问题。真机未运行诊断 DOL，尚未直接记录真机的分配结果。诊断插桩及测试均留在电脑，SD 未写入新核心。后续应减少同时驻留的图形缓冲并评估可重建的 SD 缓存；保留旧 KOV 入口。
