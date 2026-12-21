# Wii 复古游戏统一测试

1. Wii 主菜单的转发器应打开 `sd:/apps/emulation_wii/frontend.dol`。从这个频道进前端，在「设置 → 返回频道」确认选中的就是这个频道。
2. 先看顶部：MAME 2003-Plus 分组和 M92 合并显示为「MAME街机」；CPS-1/2/3 合并为「CPS街机」；Neo Geo 单独显示。A 键详情可看选中的实际核心。中文名不改变 ZIP 文件名。
3. 分别打开一个游戏，等待进入游戏后选核心菜单里的「退出 RetroArch / Exit」，不要只选「关闭内容」。记下是回到前端同一款游戏、回 HBC、回主菜单还是黑屏。
   - FC/SFC/GBA 各一款；PGM《三国战纪》、彩京《武装飞鸟》。
   - 专用 M92《忍者棒球》，再测一个普通 MAME 分组样本，例如 `CoreA/8ballact.zip` 或 `CoreB2/sdungeon.zip`。其余分组样本见 `mame-groups.tsv`。
   - CPS-1《快打旋风》`cps/cps1/ffight.zip`、Neo Geo《合金弹头》`neogeo/mslug.zip`。
   - CPS-3 走 FBA VM，先测有缓存的 `cps/cps3/redearth.zip` 或 `sfiii3.zip`。这份 FBA 二进制沿用既有频道返回交接，真机能否返回需要单独记下。
4. FBNeo CPS-3 新编译版是可选实验版，默认不启动。它的原版驱动需要约 80–108 MiB 连续内存；不要按可玩版验收。若需要实验，手动在 `emulators.cfg` 给一款游戏加单项覆盖，例如：
   `ROM cps/cps3/redearth.zip=sd:/apps/emulation_wii/cores/fbneo_cps3/boot.dol|split`
   删掉该行就恢复 FBA。旧 CPS-2 ROM 不匹配当前 FBNeo 清单，启动失败和返回失败应分开记录。

新增街机标题使用本地中文译名；未收录的 22 条补了中文显示名，原名和版本仍可搜索。字库覆盖检查已通过。普通 MAME/FBNeo 有各自存档目录；FBA VM 的已有缓存放在 `retroarch/system/cache`。无模拟器运行验收，没有重装 WAD。

