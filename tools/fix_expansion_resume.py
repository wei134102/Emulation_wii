from pathlib import Path
root=Path(__file__).resolve().parents[1];p=root/'source/main.c'
s=p.read_text(encoding='utf8')
old="""    char *tab = state + sizeof(header) - 1;
    if (*tab < '0' || *tab >= '0' + sizeof(systems) / sizeof(*systems) || tab[1] != '\\n') goto end;
    char *search = tab + 2;"""
new="""    char *tab = state + sizeof(header) - 1;
    size_t tab_index = 0;
    unsigned digits = 0;
    while (*tab >= '0' && *tab <= '9' && digits < 3) {
        tab_index = tab_index * 10 + (size_t)(*tab++ - '0');
        ++digits;
    }
    if (!digits || *tab != '\\n' || tab_index >= sizeof(systems) / sizeof(*systems)) goto end;
    char *search = tab + 1;"""
assert s.count(old)==1
s=s.replace(old,new,1)
old="    const size_t tab_index = (size_t)(*tab - '0');\n"
assert s.count(old)==1
s=s.replace(old,'',1)
p.write_text(s,encoding='utf8',newline='\n')
q=root/'tools/build_console_expansion.py';s=q.read_text(encoding='utf8')
s=s.replace("assert s.count(b'else \"0.7.2\"')==1;","assert s.count(b'else \"0.7.2\"')+s.count(b'else \"0.8.0\"')==1;")
q.write_text(s,encoding='utf8',newline='\n')