퍼징에서 패닉·무한루프·메모리 폭발 크래시는 0건이었다(이전 세션 13 대상, 이번 HEAD 5 대상 × 3분).
아래는 속성 위반(= 알려진 결함)을 일으키는 입력이다. 이전 세션의 testdata/fuzz 원본 파일은 유실됐고, 이 파일들은 대화 기록의 입력으로 다시 만든 것이다
(이번 실행에서 퍼저가 저장한 파일이 아니다). 퍼징 시험 본문은 이 결함 입력을 건너뛰도록 되어 있으므로, 결함을 고친 뒤 건너뛰기 조건을 지우고
해당 패키지의 testdata/fuzz/<대상>/ 에 복사해 회귀 코퍼스로 쓴다.

대상 -> 파일 -> 결함
FuzzDecodeCursor      -> FuzzDecodeCursor_zero_key            -> QA1-11
FuzzResolveIP         -> FuzzResolveIP_zone                   -> QA1-27
FuzzQueryAndPath      -> FuzzQueryAndPath_nan                 -> QA1-01
FuzzRequestBody       -> FuzzRequestBody_nbsp                 -> QA1-02
FuzzSQLParsersNoCrash -> (속성 위반 아님) check 의 QA1-20 입력은 knownbug 시험에 있다
