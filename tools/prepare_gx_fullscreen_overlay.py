'''Fix the GX overlay full-screen flag in a private RetroArch display source.
The normal game viewport is unchanged; temporary viewport applies only to full-screen overlays.
'''
from pathlib import Path
import argparse
def patch(s):
    def once(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError('GX anchor mismatch '+a[:80])
        s=s.replace(a,b,1)
    first='   if (gx_is_valid_xorigin(gx, gx->xOrigin + x))'
    last='   VIDEO_Configure(&gx_mode);'
    a=s.index(first,s.index('static void gx_resize('))
    b=s.index(last,a)
    # When a fullscreen overlay uses the full framebuffer, keep VI output origin
    # at its normal base. Leave the intended game position in EFB coordinates.
    old=s[a:b]
    s=s[:a]+'''#ifdef HAVE_OVERLAY
   if (gx->overlay_full_screen)
   {
      gx_mode.viXOrigin = gx->xOrigin;
      gx_mode.viYOrigin = gx->yOrigin;
   }
   else
#endif
   {
'''+old+'''   }

'''+s[b:]
    once('   if (gx)\n      gx->overlay_full_screen = enable;','''   if (gx && gx->overlay_full_screen != enable)
   {
      gx->overlay_full_screen = enable;
      gx->should_resize = true;
   }''')
    start=s.index('static void gx_render_overlay(void *data)')
    end=s.index('static const video_overlay_interface_t',start)
    part=s[start:end]
    assert part.count('   GX_SetCurrentMtx(GX_PNMTX1);')==1
    part=part.replace('   GX_SetCurrentMtx(GX_PNMTX1);','''   if (gx->overlay_full_screen)
      GX_SetViewportJitter(0, 0, gx->vp.full_width, gx->vp.full_height, 0, 1, 1);

   GX_SetCurrentMtx(GX_PNMTX1);''')
    anchor='   GX_SetVtxDesc(GX_VA_POS, GX_INDEX8);'
    assert part.count(anchor)==1
    part=part.replace(anchor,'''   if (gx->overlay_full_screen)
      GX_SetViewportJitter(gx->vp.x, gx->vp.y, gx->vp.width, gx->vp.height, 0, 1, 1);

'''+anchor)
    return s[:start]+part+s[end:]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(patch(a.source.read_text(encoding='utf8')),encoding='utf8',newline='\n')
