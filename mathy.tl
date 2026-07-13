# A nested library -- lives at examples/utils/mathy.tl, imported with
# LIB UTILS.MATHY (dotted path -> nested folder).

FUN DOUBLE(X) {
    RET X MUL 2
}

FUN SQUARE(X) {
    RET X MUL X
}

NUM VERSION = 1.0
