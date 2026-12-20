/* Link the Homebrew Channel return callback in the libogc callback area.
   Its zero-filled workspace is touched only after the launched app exits. */
OUTPUT_ARCH(powerpc:common)
ENTRY(_start)
SECTIONS {
  . = 0x80001800;
  .text : { KEEP(*(.init)) *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) *(.sdata2 .sdata2.*) }
  .data : { *(.data .data.*) *(.sdata .sdata.*) }
  __stub_image_end = .;
  ASSERT(__stub_image_end <= 0x80002f00, "stub image overlaps its configuration")
  . = 0x80004000;
  .bss (NOLOAD) : {
    __sbss_start = .;
    *(.sbss .sbss.* .sbss2 .sbss2.* .bss .bss.* COMMON)
    __bss_end = .;
  }
  _SDA_BASE_ = 0;
  _SDA2_BASE_ = 0;
  /DISCARD/ : { *(.eh_frame .eh_frame_hdr .comment .note*) }
}
