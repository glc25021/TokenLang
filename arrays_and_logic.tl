# Array literals + indexing (sugar over TAB/PUSH/GET/SET)
TAB NUMS = [10, 20, 30, 40]
OUT("NUMS[0] =", NUMS[0])
OUT("NUMS[3] =", NUMS[3])
NUMS[1] = 99
OUT("after NUMS[1] = 99:", NUMS[1])
OUT("length:", LEN(NUMS))

FOR N IN NUMS {
    OUT("value:", N)
}

# nested arrays -- indexing chains naturally
TAB GRID = [[1, 2, 3], [4, 5, 6]]
OUT("GRID[0][2] =", GRID[0][2])
OUT("GRID[1][0] =", GRID[1][0])

# string indexing
STR WORD = "TOKEN"
OUT("first char:", WORD[0], "last char:", WORD[4])

# AND / OR (short-circuit, returns the deciding value rather than
# forcing a strict TRU/FAL, same as Python/JS)
INT A = 5
INT B = 0

OUT("A AND B =", A AND B)
OUT("A OR B =", A OR B)
OUT("TRU AND FAL =", TRU AND FAL)
OUT("FAL OR TRU =", FAL OR TRU)

IF (A > 0 AND B == 0) {
    OUT("compound condition: A is positive AND B is zero")
}

IF (A > 100 OR B == 0) {
    OUT("compound condition: A is huge OR B is zero (OR short-circuits here)")
}

# NOT still binds looser than comparisons
IF (NOT A == B) {
    OUT("NOT (A == B) is TRU, since A != B")
}
