!to "build/bin/screen.prg",cbm
*=$0801
!word next
!word 10
!byte $9e
!text "2061"
!byte 0
next: !word 0
  lda #1
  sta $d020
  rts
