# PGM 中文名称导入资料

来源：本机 FBNeo PGM 合集的 support/command.dat 中带 ROM 短名的标题；不足部分对照项目本机的 FBNeo 驱动名称与母版；少量统一项目常用中文写法。未提取招式正文。config/localisation/Chinese (Simplified).flt 是程序界面翻译；config/FBNeo64.roms.dat 不是中文名称数据库。没有运行下载的 Windows 程序。

- pgm-title-db.tsv：研究索引。278 个非 BIOS 短名，包含未通过筛选的条目；看 wii_status 判断是否属于候选，不把名称匹配当作兼容性。
- pgm-gamelist.xml + pgm-aliases.tsv：Windows Library Exporter 的两个输入。只纳入本地经过 ROM 文件校验的 157 个游戏集；153 有中文名，4 保留原名。地区或改版短名单独保留，继承的名称不等于该版本已实测。
- catalog.tsv + font.ttf：由项目导入器与开源霞鹜文楷子集生成的 PGM-only 样本。不直接覆盖已经含 FC/SFC/GBA 的整卡目录和字库；应合并所有平台后统一重导出。
- 没有覆盖原合集、SD 卡或 ROM。ZIP 文件名仍使用原始短名。中文表与描述、封面和启动核心是不同的数据。
