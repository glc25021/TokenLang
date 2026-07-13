# A user-defined library. Anything defined at the top level here
# becomes available on the module object after `LIB SHAPES_LIB`.

FUN CIRCLE_AREA(R) {
    RET 3.14159 MUL R MUL R
}

FUN RECT_AREA(W, H) {
    RET W MUL H
}

CLA CIRCLE {
    FUN INIT(R) {
        SELF.R = R
    }
    FUN AREA() {
        RET CIRCLE_AREA(SELF.R)
    }
}

NUM GREETING_NUMBER = 42.0
