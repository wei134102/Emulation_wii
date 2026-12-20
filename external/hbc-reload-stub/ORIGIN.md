# Homebrew Channel reload stub
Source: https://github.com/fail0verflow/hbc/tree/master/channel/channelapp/stub
License: upstream GPL v2 or later; see COPYING and source headers.
Only the ordinary reload stub is included. No channel installer, IOS patches,
or title-signing tools are included. config.h is reduced to the stub settings.

Upstream commit: 13305cfbe5db47eebc5e62aeed14f7adfbb83a5a.
ew-return.ld is a local build adaptation for current devkitPPC. It keeps the
callback image and zero-fill workspace outside its configuration record.
Build with tools/build_reload_stub.py, which also validates the memory map.
