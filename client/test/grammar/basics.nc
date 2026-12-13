; SYNTAX TEST "source.gcode.haas" "Haas NGC basics"
%
; <- punctuation.definition.tape.gcode
O01000 (FACE MILL)
; <- entity.name.function.program.gcode
;      ^^^^^^^^^^^ comment.block.gcode
N10 G00 G90 X1. Y-2.5
; <- entity.name.tag.label.gcode
;   ^^^ keyword.other.gcode.g
;           ^ variable.parameter.axis.gcode
;            ^^ constant.numeric.gcode
/ M01
; <- punctuation.block-delete.gcode
; ^^^ keyword.other.gcode.m
T3 M06
; <- support.type.tool.gcode
#100 = [#1 + 2.] * SIN[30.]
; <- variable.other.macro.gcode
;                  ^^^ support.function.gcode
IF [#1EQ#0] GOTO10
; <- keyword.control.macro.gcode
;     ^^ keyword.operator.word.gcode
;           ^^^^ keyword.control.macro.gcode
WHILE [#1 LT 3.] DO1
; <- keyword.control.macro.gcode
;                ^^ keyword.control.macro.gcode
G01 X1. (A (B) C)
;               ^ invalid.illegal.gcode
#1 = FUP[2.]
;    ^^^ invalid.illegal.gcode
g01 x1.
; <- invalid.illegal.gcode
M30
%
