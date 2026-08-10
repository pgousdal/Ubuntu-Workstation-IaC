.export _main
.export __LOADADDR__: absolute
__LOADADDR__ = $0801
.segment "LOADADDR"
.word __LOADADDR__
.segment "CODE"
_main:
  lda #0
  rts
