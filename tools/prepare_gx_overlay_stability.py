'''Prepare GX overlay stability fixes in isolated source files.
Only zero interactive descriptor handling and GX-compatible texture upload.
'''
from pathlib import Path
import argparse
def patches(tree,output,fullscreen_source):
    def once(s,a,b):
        if s.count(a)!=1:raise ValueError('anchor mismatch '+a[:80])
        return s.replace(a,b,1)
    t='tasks/task_overlay.c'
    s=(tree/t).read_text(encoding='utf8')
    s=once(s,'''      overlay_desc = (struct overlay_desc*)
         calloc(overlay->config.descs.size, sizeof(*overlay->descs));

      if (!overlay_desc)''','''      if (overlay->config.descs.size)
         overlay_desc = (struct overlay_desc*)
            calloc(overlay->config.descs.size, sizeof(*overlay->descs));

      if (overlay->config.descs.size && !overlay_desc)''')
    data={t:s}
    t='libretro-common/formats/image_texture.c'
    s=(tree/t).read_text(encoding='utf8')
    s=once(s,'#ifdef GEKKO\n\n#define GX_BLIT_LINE_32', '#ifdef GEKKO\n#include <malloc.h>\n\n#define GX_BLIT_LINE_32')
    a=s.index('   /* Memory allocation in libogc is extremely primitive')
    b=s.index('   tmp_pitch = ',a)
    s=s[:a]+'''   /* GX texture addresses require 32-byte alignment. Convert straight
    * into an aligned buffer, then release the original decoded image. */
   void *tmp = memalign(32, image->width * image->height * sizeof(uint32_t));

   if (!tmp)
      return false;

'''+s[b:]
    s=once(s,'   src                 = (uint16_t*)tmp;\n   dst                 = (uint16_t*)image->pixels;', '   src                 = (uint16_t*)image->pixels;\n   dst                 = (uint16_t*)tmp;')
    s=once(s,'   free(tmp);\n   return true;\n}\n#endif','   free(image->pixels);\n   image->pixels = (uint32_t*)tmp;\n   return true;\n}\n#endif')
    data[t]=s
    t='gfx/drivers/gx_gfx.c'
    s=fullscreen_source.read_text(encoding='utf8')
    s=once(s,'      GX_InitTexObjFilterMode(&g_tex.obj, GX_LINEAR, GX_LINEAR);','      GX_InitTexObjFilterMode(&o->tex, GX_LINEAR, GX_LINEAR);')
    data[t]=s
    for name,s in data.items():
        p=output/name;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(s,encoding='utf8',newline='\n')
    return list(data)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('tree',type=Path);a.add_argument('output',type=Path);a.add_argument('fullscreen_source',type=Path)
    v=a.parse_args();print(patches(v.tree,v.output,v.fullscreen_source))
