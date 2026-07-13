# Dotted LIB paths resolve to nested files: LIB UTILS.MATHY looks for
# utils/mathy.tl next to this script.

LIB UTILS.MATHY
OUT("DOUBLE(21) =", MATHY.DOUBLE(21))
OUT("SQUARE(6) =", MATHY.SQUARE(6))
OUT("version:", MATHY.VERSION)

# FRO also supports dotted paths, pulling specific members in unqualified
FRO UTILS.MATHY LIB DOUBLE
OUT("direct DOUBLE(10) =", DOUBLE(10))
