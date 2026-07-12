# TAB is TokenLang's array/dict hybrid (Lua-table style).

TAB NUMS = TABLE()
NUMS.PUSH(10)
NUMS.PUSH(20)
NUMS.PUSH(30)
OUT("NUMS len:", NUMS.LEN())
FOR N IN NUMS {
    OUT("num:", N)
}

TAB PERSON = TABLE()
PERSON.SET("NAME", "Ada")
PERSON.SET("AGE", 36)
OUT("name:", PERSON.GET("NAME"), "age:", PERSON.GET("AGE"))
OUT("has NAME?", PERSON.HAS("NAME"))
OUT("has EMAIL?", PERSON.HAS("EMAIL"))
PERSON.DEL("AGE")
OUT("has AGE after DEL?", PERSON.HAS("AGE"))

FOR K IN PERSON.KEYS() {
    OUT("key:", K)
}

OUT("global LEN() also works:", LEN(NUMS))
