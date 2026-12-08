"""T2 R1 4유형 기록 생성 + 규칙 검증. 출력: 같은 폴더 records.jsonl
실행: python3 build_records.py  (검증 오류가 있으면 exit 1)
"""
import sys
from pathlib import Path

Q, R = "T2", "R1"
# 출처 사전: key → url·publisher·date·grade (A 공식 1차 / B 언론·연구기관 / C 출처 불명)
SRC = {
    # 팩트베이스 (KOSIS API, 읽기 전용)
    "fb_d01": {"url": "https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1JC1517&conn_path=I2",
               "publisher": "국가데이터처 KOSIS (DT_1JC1517 인구총조사 성·연령별 1인가구·일반가구)", "date": "2026-10-10", "grade": "A"},
    "fb_s04": {"url": "https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1L9U101&conn_path=I2",
               "publisher": "국가데이터처 KOSIS (DT_1L9U101 가구당 월평균 가계수지, 전국 1인 이상)", "date": "2026-10-11", "grade": "A"},
    # 노인장기요양
    "nhis_segye": {"url": "https://www.segye.com/newsView/20260630504464",
                   "publisher": "세계일보 (국민건강보험공단 2025 노인장기요양보험 통계연보 인용)", "date": "2026-06-30", "grade": "B"},
    "nhis_bravo": {"url": "https://bravo.etoday.co.kr/view/atc_view/19530",
                   "publisher": "브라보마이라이프 (국민건강보험공단 2025 노인장기요양보험 통계연보 인용)", "date": "2026-06-30", "grade": "B"},
    "nhis_bravo2": {"url": "https://bravo.etoday.co.kr/view/atc_view/19535",
                    "publisher": "브라보마이라이프 (2025 노인장기요양보험 통계연보 급여비 인용)", "date": "2026-06-30", "grade": "B"},
    "nhis_kuki": {"url": "https://www.kukinews.com/article/view/kuk202506300146",
                  "publisher": "쿠키뉴스 (국민건강보험공단 2024 노인장기요양보험 통계연보 인용)", "date": "2025-06-30", "grade": "B"},
    "ltc_newsis": {"url": "https://www.newsis.com/view/NISX20260806_0003738299",
                   "publisher": "뉴시스 (보건복지부 2025 장기요양실태조사 인용)", "date": "2026-08-06", "grade": "B"},
    "ltc_kdi": {"url": "https://eiec.kdi.re.kr/policy/materialView.do?num=285126",
                "publisher": "보건복지부 보도자료 (KDI 경제정보센터 게재, 2025 장기요양실태조사)", "date": "2026-08-07", "grade": "A"},
    # 영유아
    "care_etoday": {"url": "https://www.etoday.co.kr/news/view/2471950",
                    "publisher": "이투데이 (교육부 2024 전국보육실태조사 인용)", "date": "2025-05-20", "grade": "B"},
    "care_segye": {"url": "https://www.segye.com/newsView/20250520515637",
                   "publisher": "세계일보 (교육부 2024 전국보육실태조사 인용)", "date": "2025-05-20", "grade": "B"},
    "daycare_segye": {"url": "https://www.segye.com/newsView/20260805510173",
                      "publisher": "세계일보 (한국사회보장정보원 어린이집 현황 인용)", "date": "2026-08-05", "grade": "B"},
    "kinder_asiae": {"url": "https://view.asiae.co.kr/article/2025082809583626415",
                     "publisher": "아시아경제 (교육부 2025 교육기본통계 인용)", "date": "2025-08-28", "grade": "B"},
    "edustat_kdi": {"url": "https://eiec.kdi.re.kr/policy/materialView.do?num=285801",
                    "publisher": "교육부 보도자료 (KDI 경제정보센터 게재, 2026 교육기본통계)", "date": "2026-08-26", "grade": "A"},
    # 초등 돌봄
    "neul_fn2026": {"url": "https://www.fnnews.com/news/202602031824532493",
                    "publisher": "파이낸셜뉴스 (교육부 2026 온동네 초등돌봄·교육 추진방안 인용)", "date": "2026-02-03", "grade": "B"},
    "neul_fn2024": {"url": "https://www.fnnews.com/news/202410161036379096",
                    "publisher": "파이낸셜뉴스 (교육부 늘봄학교 지원본부 회의 자료 인용)", "date": "2024-10-16", "grade": "B"},
    "neul_korea2024": {"url": "https://m.korea.kr/briefing/policyBriefingView.do?newsId=156623694",
                       "publisher": "교육부 브리핑 (대한민국 정책브리핑, 2024학년도 늘봄학교 참여 현황)", "date": "2024-04-03", "grade": "A"},
    "vac_kdi": {"url": "https://eiec.kdi.re.kr/policy/materialView.do?num=284544",
                "publisher": "교육부 보도자료 (KDI 경제정보센터 게재, 2026 여름방학 초등돌봄·교육)", "date": "2026-07-22", "grade": "A"},
    "vac_fn": {"url": "https://www.fnnews.com/news/202607221158349746",
               "publisher": "파이낸셜뉴스 (교육부 여름방학 초등돌봄 발표 인용)", "date": "2026-07-22", "grade": "B"},
    # 생활시간
    "tus_kdi": {"url": "https://eiec.kdi.re.kr/policy/materialView.do?num=269141",
                "publisher": "통계청 보도자료 (KDI 경제정보센터 게재, 2024년 생활시간조사 결과)", "date": "2025-07-28", "grade": "A"},
    "tus_daum": {"url": "https://v.daum.net/v/20250728120242915",
                 "publisher": "다음뉴스 게재 기사 (통계청 2024년 생활시간조사 인용)", "date": "2025-07-28", "grade": "B"},
    "tus_newsis2026": {"url": "https://www.newsis.com/view/NISX20260515_0003631826",
                       "publisher": "뉴시스 (생활시간조사 25주년 학술대회 발표 인용)", "date": "2026-05-16", "grade": "B"},
    # 아이돌봄서비스
    "idol_asiae": {"url": "https://view.asiae.co.kr/article/2026062215333962687",
                   "publisher": "아시아경제 (김한규 의원실 제출 성평등가족부 자료 인용)", "date": "2026-06-22", "grade": "B"},
    "idol_mt": {"url": "https://www.mt.co.kr/policy/2026/08/13/2026081309083244523",
                "publisher": "머니투데이 (성평등가족부 2025 아이돌봄서비스 실태조사 인용)", "date": "2026-08-13", "grade": "B"},
    "idol_newsis2026": {"url": "https://mobile.newsis.com/view/NISX20251230_0003459745",
                        "publisher": "뉴시스 (성평등가족부 2026년 시행 사업 인용)", "date": "2025-12-31", "grade": "B"},
    "idol_newsis2025": {"url": "https://www.newsis.com/view/NISX20250113_0003029586",
                        "publisher": "뉴시스 (여성가족부 2025 아이돌봄서비스 개편 인용)", "date": "2025-01-13", "grade": "B"},
}
def src(*keys): return [dict(SRC[k], key=k) for k in keys]

base = dict(question=Q, question_version="v1.0", first_seen=R, last_seen=R, status="유효", replaces=None, check_flags=[])
records = []
def add(**kw):
    r = dict(base); r.update(kw); records.append(r)

M = lambda n: f"{Q}-M-{n:03d}"
E_ = lambda n: f"{Q}-E-{n:03d}"
I_ = lambda n: f"{Q}-I-{n:03d}"
F_ = lambda n: f"{Q}-F-{n:03d}"

# ---------- 지표 (M) ----------
# K1 영유아 기관 이용률
add(id=M(1), type="지표", indicator="T2-K1", importance=3, representative=True,
    statement="2024년 6세 미만 영유아의 81.8%가 어린이집(55.3%)이나 유치원(26.5%)을 이용했다. 반일제 이상 학원 2.5%를 더하면 기관 이용은 84.3%이고, 어느 기관도 이용하지 않는 영유아는 15.7%다.",
    value=81.8, unit="%", as_of="2024", region="KR",
    definition="교육부 2024 전국보육실태조사(영유아 2,494가구 표본), 아동 기준 이용 기관 분포. 81.8%는 어린이집과 유치원 비율의 합(계산값)",
    prev_value=None, extra={"breakdown": {"어린이집": 55.3, "유치원": 26.5, "반일제 이상 학원": 2.5, "기관 미이용": 15.7}},
    sources=src("care_etoday"), verified=True,
    check_flags=["확인 필요: 교육부 원문 보고서 미확인. 표본조사 값이라 행정통계 기반 이용률과 정의가 다르다",
                 "확인 필요: 2021년 조사의 같은 항목 비교값 미확보"])
add(id=M(2), type="지표", indicator="T2-K1", importance=2, representative=False,
    statement="어린이집 이용 아동은 2021년 118만 4,716명에서 2025년 말 88만 7,764명으로 4년 사이 25.1% 줄었다. 2026년 6월 말에는 80만 3,062명이다.",
    value=887764, unit="명", as_of="2025-12", region="KR",
    definition="한국사회보장정보원 집계 어린이집 재원 아동 수(연말 기준, 2026년은 6월 말)", prev_value=1184716,
    extra={"series": {"2021": 1184716, "2025-12": 887764, "2026-06": 803062}},
    sources=src("daycare_segye"), verified=True,
    check_flags=["확인 필요: 2026년 6월 값은 연중 시점이라 연말 값과 바로 비교하지 않는다"])
add(id=M(3), type="지표", indicator="T2-K1", importance=1, representative=False,
    statement="2025년 4월 1일 기준 유치원 원아는 48만 1,525명으로 1년 전보다 1만 7,079명(3.4%) 줄었다.",
    value=481525, unit="명", as_of="2025-04", region="KR",
    definition="교육부 2025 교육기본통계, 매년 4월 1일 기준. 직전값은 기사 감소폭으로 역산", prev_value=498604,
    sources=src("kinder_asiae"), verified=True,
    check_flags=["확인 필요: 2026 교육기본통계(2026-08-26 발표)의 유치원 원아 수는 첨부 원문에서 다시 확인"])

# K2 초등 방과후 돌봄 참여
add(id=M(4), type="지표", indicator="T2-K2", importance=3, representative=True,
    statement="2025년 늘봄학교에는 초등 1·2학년 약 55만 2천 명이 참여했다. 참여율은 81.3%다. 초1만 대상이던 2024년 2학기 참여율은 82.7%였다.",
    value=552000, unit="명", as_of="2025", region="KR",
    definition="교육부 집계 늘봄학교 초1·2 참여 학생 수(매일 2시간 무상 프로그램 포함). 2024년 값은 9월 27일 기준 초1(특수 포함 35만 4,409명) 대비 참여율",
    prev_value=None, extra={"rate_series": {"2024-03 초1": 74.0, "2024-09 초1": 82.7, "2025 초1·2": 81.3}},
    sources=src("neul_fn2026", "neul_fn2024", "neul_korea2024"), verified=True,
    check_flags=["확인 필요: 2025년 참여 학생 수는 교육부 원문 보도자료가 아닌 언론 인용값"])
add(id=M(5), type="지표", indicator="T2-K2", importance=2, representative=False,
    statement="2025년 초등 3학년 방과후학교 참여율은 42.4%다. 교육부는 2026년 목표를 60%로 잡았다.",
    value=42.4, unit="%", as_of="2025", region="KR",
    definition="교육부 집계 초3 방과후학교 참여율. 60%는 2026년 정책 목표", prev_value=None,
    sources=src("neul_fn2026"), verified=True)
add(id=M(6), type="지표", indicator="T2-K2", importance=2, representative=False,
    statement="2026년 여름방학 초등 돌봄·교육 참여 예정 학생은 초1~6 합계 97만 2천 명으로 2025년보다 4만 2천 명(4.5%) 많다. 초3은 17만 8천 명으로 16.3% 늘었다.",
    value=972000, unit="명", as_of="2026-07", region="KR",
    definition="교육부 집계 방학 중 초등 돌봄·교육 참여 예정 학생 수(초1~6). 2025년 값은 93만 명", prev_value=930000,
    sources=src("vac_kdi", "vac_fn"), verified=True)

# K3 가족 돌봄 시간
add(id=M(7), type="지표", indicator="T2-K3", importance=3, representative=True,
    statement="2024년 18세 미만 자녀를 둔 맞벌이 가구에서 아내의 가사노동은 하루 3시간 32분, 남편은 1시간 24분이다. 5년 전보다 아내는 17분 줄고 남편은 13분 늘었다.",
    value=212, unit="분/일", as_of="2024", region="KR",
    definition="통계청 2024 생활시간조사, 18세 미만 자녀가 있는 맞벌이 가구 아내의 하루 평균 가사노동 시간. 남편 84분. 가사노동은 가정관리와 가족 및 가구원 돌보기를 합친 범주",
    prev_value=229, extra={"series": {"2019 아내": 229, "2024 아내": 212, "2019 남편": 71, "2024 남편": 84}},
    sources=src("tus_daum", "tus_kdi"), verified=True,
    check_flags=["확인 필요: '가족 및 가구원 돌보기' 단독 평균시간(전체 인구 요일평균)은 통계청 보고서 원표에서 다시 확인",
                 "확인 필요: 2019년 값은 기사 증감폭으로 역산"])
add(id=M(8), type="지표", indicator="T2-K3", importance=1, representative=False,
    statement="생활시간조사 원자료 분석에서 맞벌이 부부의 가사·돌봄 시간 격차는 2014년 180분에서 2024년 103분으로 줄었다. 2024년 아내는 181분, 남편은 78분이다.",
    value=103, unit="분/일", as_of="2024", region="KR",
    definition="생활시간조사 25주년 학술대회 연구 발표(2014·2024 비교). 표본 정의가 M-007과 다르다", prev_value=180,
    sources=src("tus_newsis2026"), verified=True,
    check_flags=["확인 필요: 연구자 분석값으로 통계청 공표 정의(18세 미만 자녀 맞벌이 가구)와 대상이 다르다"])

# K4 장기요양
add(id=M(9), type="지표", indicator="T2-K4", importance=3, representative=True,
    statement="2025년 노인장기요양보험 인정자는 123만 5,045명으로 1년 전보다 7만 15명(6.0%) 늘었다. 2024년에도 6.1% 늘었다.",
    value=1235045, unit="명", as_of="2025", region="KR",
    definition="국민건강보험공단 노인장기요양보험 통계연보, 연말 기준 장기요양 등급(1~5등급·인지지원등급) 인정자", prev_value=1165030,
    extra={"series": {"2024": 1165030, "2025": 1235045}, "by_grade_2025": {"1등급": 54999, "2등급": 100686, "3등급": 325661, "4등급": 577572, "5등급": 146088, "인지지원": 30039}},
    sources=src("nhis_segye", "nhis_bravo", "nhis_kuki"), verified=True,
    check_flags=["확인 필요: 재가급여 이용자 수 단독 값은 통계연보 원표에서 확보해야 한다"])
add(id=M(10), type="지표", indicator="T2-K4", importance=2, representative=False,
    statement="2025년 실제로 급여를 이용한 장기요양 수급자는 120만 7,651명이다. 2025 장기요양실태조사에서 수급자의 약 80%는 재가급여, 약 20%는 시설급여를 이용했다. 수급자의 45.8%는 혼자 산다.",
    value=1207651, unit="명", as_of="2025", region="KR",
    definition="통계연보 급여 이용 수급자 수. 재가·시설 비율은 보건복지부 장기요양실태조사(2025년 8~11월, 수급자 4,500명 표본)", prev_value=None,
    sources=src("nhis_segye", "ltc_newsis"), verified=True,
    check_flags=["확인 필요: 재가·시설 비율은 표본조사 값이라 통계연보 급여 종류별 수급자 수와 다를 수 있다"])
add(id=M(11), type="지표", indicator="T2-K4", importance=2, representative=False,
    statement="2025년 장기요양 급여비는 17조 6,840억 원으로 1년 전보다 9.3% 늘었다. 이 중 91.4%를 공단이 부담했고, 공단 부담금 가운데 재가급여가 10조 1,897억 원, 시설급여가 5조 9,455억 원이다.",
    value=176840, unit="억 원", as_of="2025", region="KR",
    definition="통계연보 장기요양 급여비(공단 부담금+본인 부담금), 명목", prev_value=161762,
    extra={"nhis_share_series": {"2021": 90.8, "2022": 91.0, "2023": 91.0, "2024": 91.3, "2025": 91.4}},
    sources=src("nhis_bravo2", "nhis_segye"), verified=True)
add(id=M(12), type="지표", indicator="T2-K4", importance=1, representative=False,
    statement="2025년 장기요양 인정자는 65세 이상 의료보장 적용인구 1,100만 3천 명의 약 11.2%다.",
    value=11.2, unit="%", as_of="2025", region="KR",
    definition="인정자 1,235,045명 ÷ 65세 이상 의료보장 적용인구 11,003,000명(계산값)", prev_value=None,
    sources=src("nhis_bravo"), verified=True,
    check_flags=["확인 필요: 공단 공식 노인인구 대비 인정률이 아닌 계산값"])

# K5 독거노인 가구 (팩트베이스 D01)
SER65 = {"2019": 1532847, "2020": 1660711, "2021": 1824434, "2022": 1973416, "2023": 2138107, "2024": 2288807, "2025": 2455947}
add(id=M(13), type="지표", indicator="T2-K5", importance=3, representative=True,
    statement="2025년 가구주가 65세 이상인 1인가구는 245만 5,947가구로 1년 전보다 16만 7,140가구(7.3%) 늘었다. 2020년 166만 가구에서 5년 사이 1.48배가 됐다.",
    value=2455947, unit="가구", as_of="2025", region="KR",
    definition="팩트베이스(KOSIS API) 값. 인구총조사 등록센서스 1인가구 중 연령 65~69세부터 85세 이상까지 합계(DT_1JC1517, 성별 계)",
    prev_value=2288807, extra={"series": SER65}, sources=src("fb_d01"), verified=True)
add(id=M(14), type="지표", indicator="T2-K5", importance=2, representative=False,
    statement="65세 이상 1인가구는 2025년 일반가구의 10.9%로 2020년 7.9%보다 3.0%p 높다.",
    value=10.9, unit="%", as_of="2025", region="KR",
    definition="팩트베이스(KOSIS API) 값으로 계산. 65세 이상 1인가구 ÷ 일반가구(DT_1JC1517 일반가구 계). 2025년 22,495,096가구, 2020년 20,926,710가구",
    prev_value=7.9, extra={"series": {"2020": 7.9, "2023": 9.7, "2024": 10.3, "2025": 10.9}},
    sources=src("fb_d01"), verified=True)

# K6 아이돌봄서비스
add(id=M(15), type="지표", indicator="T2-K6", importance=3, representative=True,
    statement="2025년 정부 아이돌봄서비스 신청 가구는 18만 3,794가구로 1년 전보다 4만 4,286가구 늘었다. 같은 해 연계를 기다린 대기 가구는 1만 1,645가구, 평균 대기일은 39.4일이다.",
    value=183794, unit="가구", as_of="2025", region="KR",
    definition="성평등가족부가 국회(김한규 의원실)에 낸 아이돌봄서비스 신청·대기 현황. 이용 가구가 아닌 신청 가구. 아이돌보미 31,718명",
    prev_value=139508, extra={"waiting_households": {"2024": 9519, "2025": 11645}, "avg_wait_days": {"2020": 8.3, "2021": 19.0, "2022": 27.8, "2023": 33.0, "2024": 32.8, "2025": 39.4}},
    sources=src("idol_asiae"), verified=True,
    check_flags=["확인 필요: 지표 정의(이용 가구)와 달리 신청 가구 값이다. 이용 가구 실적은 성평등가족부 원자료에서 확보",
                 "확인 필요: 2024년 신청 가구는 기사 증가폭으로 역산"])
add(id=M(16), type="지표", indicator="T2-K6", importance=1, representative=False,
    statement="정부는 2025년 아이돌봄서비스 지원 규모를 11만 가구에서 12만 가구로 늘리고 지원 소득 기준을 중위소득 150%에서 200% 이하로 넓혔다.",
    value=120000, unit="가구", as_of="2025", region="KR",
    definition="여성가족부(현 성평등가족부) 2025년 지원 목표 가구 수. 실적 아님", prev_value=110000,
    sources=src("idol_newsis2025"), verified=True,
    check_flags=["확인 필요: 목표치이며 이용 실적이 아니다"])

# K7 가사·돌봄 서비스 지출 (팩트베이스 S04)
SER_S04 = {"2019": 14122, "2020": 12369, "2021": 15001, "2022": 12849, "2023": 13470, "2024": 13606, "2025": 10103}
add(id=M(17), type="지표", indicator="T2-K7", importance=3, representative=True,
    statement="가구당 월평균 가사서비스 지출은 2019~2024년 1만 2천~1만 5천 원 사이였고, 2025년에는 1만 103원이다. 가계 소비지출에서 차지하는 몫은 작다.",
    value=10103, unit="원/월", as_of="2025", region="KR",
    definition="팩트베이스(KOSIS API) 값. 가계동향조사 가구당 월평균 가사서비스 지출(전국 1인 이상, 명목)",
    prev_value=13606, extra={"series": SER_S04}, sources=src("fb_s04"), verified=True,
    check_flags=["확인 필요: 2025년 값이 전년보다 25.7% 낮다. 지출 분류 개편 여부를 KOSIS 주석에서 확인",
                 "확인 필요: 명목값이며 소비자물가로 실질화하지 않았다"])
add(id=M(18), type="지표", indicator="T2-K7", importance=2, representative=False,
    statement="2025년 아이돌봄서비스 이용 가구의 본인 부담은 월평균 35만 7천 원이다. 소득 구간별로 가형 25만 원, 마형 76만 3천 원으로 차이가 크다.",
    value=357000, unit="원/월", as_of="2025", region="KR",
    definition="성평등가족부 2025 아이돌봄서비스 실태조사, 이용 가구 월평균 본인 부담금", prev_value=None,
    sources=src("idol_mt"), verified=True)
add(id=M(19), type="지표", indicator="T2-K7", importance=1, representative=False,
    statement="2024년 영유아 가구의 월평균 총 양육비는 111만 6천 원으로 2021년 97만 6천 원보다 14만 원 늘었다. 가구 소득 대비 비중은 19.3%에서 17.8%로 낮아졌다.",
    value=1116000, unit="원/월", as_of="2024", region="KR",
    definition="교육부 2024 전국보육실태조사, 보육·교육비와 식비·의류비를 포함한 영유아 가구 월평균 양육비(명목)", prev_value=976000,
    sources=src("care_etoday", "care_segye"), verified=True,
    check_flags=["확인 필요: 가사·돌봄 서비스 지출과 범위가 다르다(양육 관련 총지출)"])

# ---------- 사건 (E) ----------
add(id=E_(1), type="사건", importance=2, date="2025-12-31", actor="성평등가족부",
    statement="2026년부터 아이돌봄서비스 정부 지원 소득 기준을 중위소득 200% 이하에서 250% 이하로 넓힌다고 밝혔다. 아이돌봄사 국가자격제와 민간 돌봄기관 등록제는 2026년 4월 23일 시행 예정이다.",
    sources=src("idol_newsis2026"), verified=True)
add(id=E_(2), type="사건", importance=3, date="2026-02-03", actor="교육부",
    statement="늘봄학교를 학교와 지역이 함께 맡는 '온동네 초등돌봄·교육'으로 바꾸는 2026년 추진방안을 발표했다. 초1·2는 매일 2시간 무상 프로그램을 유지하고, 초3에는 연 50만 원 방과후 이용권을 준다. 예산은 1,060억 원이다.",
    sources=src("neul_fn2026"), verified=True)
add(id=E_(3), type="사건", importance=2, date="2026-06-22", actor="국회 김한규 의원실",
    statement="성평등가족부 자료를 인용해 2025년 아이돌봄서비스 대기 가구가 1만 1,645가구로 1년 사이 22% 늘었다고 공개했다.",
    sources=src("idol_asiae"), verified=True)
add(id=E_(4), type="사건", importance=3, date="2026-06-30", actor="국민건강보험공단",
    statement="2025 노인장기요양보험 통계연보를 발간했다. 인정자 123만 5,045명, 급여비 17조 6,840억 원으로 둘 다 역대 최대다.",
    sources=src("nhis_segye", "nhis_bravo"), verified=True)
add(id=E_(5), type="사건", importance=2, date="2026-07-22", actor="교육부",
    statement="2026년 여름방학 초등 돌봄·교육 참여 예정 학생이 97만 2천 명이라고 발표했다. 17개 시군구를 방학 중 돌봄 우수모델로 골랐다.",
    sources=src("vac_kdi", "vac_fn"), verified=True)
add(id=E_(6), type="사건", importance=2, date="2026-08-05", actor="한국사회보장정보원 자료(언론 보도)",
    statement="2026년 6월 말 어린이집은 2만 5,082곳으로 2025년 말보다 982곳 줄었다. 같은 기간 0세 재원 아동은 12만 9,717명에서 9만 5,635명으로 줄었다.",
    sources=src("daycare_segye"), verified=True)
add(id=E_(7), type="사건", importance=3, date="2026-08-06", actor="보건복지부",
    statement="2025 장기요양실태조사 결과를 발표했다. 재가급여 수급자의 69.4%가 건강이 나빠져도 지금 집에 살기를 원했다(2022년 49.8%). 재가 수급자 가족의 43.5%는 집에서 계속 돌보겠다고 답했다(2022년 29.5%). 수급자 가족의 51.6%는 여전히 돌봄 부담을 느낀다.",
    sources=src("ltc_kdi", "ltc_newsis"), verified=True,
    check_flags=["확인 필요: 발표일은 언론 기준 8월 6일, 정책자료 게재일은 8월 7일"])
add(id=E_(8), type="사건", importance=2, date="2026-08-13", actor="성평등가족부",
    statement="2025 아이돌봄서비스 실태조사 결과를 발표했다. 전반 만족도는 5점 만점에 3.9점, 연계 대기기간 만족도는 2.9점이다. 이용 가구의 19.1%가 3개월 이상 기다렸다.",
    sources=src("idol_mt"), verified=True)
add(id=E_(9), type="사건", importance=1, date="2026-08-26", actor="교육부",
    statement="2026 교육기본통계를 발표했다. 유·초·중등 학생은 536만 2,281명으로 1년 사이 18만 9천 명 줄었다.",
    sources=src("edustat_kdi"), verified=True)

# ---------- 해석 (I) ----------
add(id=I_(1), type="해석", importance=3, target="영유아 돌봄의 공공 이전", direction="강화",
    statement="영유아 돌봄은 이미 기관으로 넘어갔다. 6세 미만의 81.8%가 어린이집·유치원을 이용한다. 아동 수가 빠르게 줄어 기관 수도 함께 줄고 있으며, 이용 비율보다 공급망 유지가 쟁점이 됐다.",
    basis=[M(1), M(2), E_(6)])
add(id=I_(2), type="해석", importance=3, target="초등 돌봄의 공공 이전", direction="강화",
    statement="초등 저학년 돌봄은 학교로 넘어오는 중이다. 초1·2의 81.3%가 늘봄학교에 참여하고, 2026년부터 초3 이용권과 방학 돌봄으로 대상이 넓어졌다. 다만 무상 프로그램은 하루 2시간이라 나머지 시간은 가족과 사교육이 맡는다.",
    basis=[M(4), M(5), M(6), E_(2), E_(5)])
add(id=I_(3), type="해석", importance=3, target="노부모 돌봄의 공적 보험 이용", direction="강화",
    statement="노부모 돌봄에서 공적 장기요양 이용이 해마다 6%씩 늘고 있다. 급여비의 91.4%를 공단이 부담해 비용은 공공이 대부분 진다. 65세 이상 1인가구가 연 7% 넘게 늘어 수요도 같이 커진다.",
    basis=[M(9), M(11), M(13), E_(4)])
add(id=I_(4), type="해석", importance=3, target="집에서 받는 노인 돌봄(재가) 선호", direction="강화",
    statement="노인 돌봄의 장소는 시설보다 집 쪽으로 옮겨 가고 있다. 수급자의 약 80%가 재가급여를 쓰고, 집에 계속 살겠다는 재가 수급자는 3년 사이 49.8%에서 69.4%로 늘었다. 집에서 돌보면 공공 서비스 사이의 시간을 가족이 메워야 한다.",
    basis=[M(10), E_(7)])
add(id=I_(5), type="해석", importance=2, target="공공 아이돌봄(가정 방문형) 공급 여력", direction="약화",
    statement="가정으로 찾아가는 공공 아이돌봄은 수요를 따라가지 못한다. 2025년 신청은 18만 가구를 넘었지만 대기 가구가 1만 1,645가구로 늘고 평균 대기일도 39.4일로 길어졌다. 2026년 소득 기준 확대로 신청은 더 늘 수 있다.",
    basis=[M(15), E_(1), E_(3), E_(8)])
add(id=I_(6), type="해석", importance=2, target="가족 안 돌봄 분담(남편 몫)", direction="강화",
    statement="가족 안에서는 남편 몫이 조금씩 커진다. 18세 미만 자녀를 둔 맞벌이 가구에서 남편의 가사노동은 5년 사이 13분 늘고 아내는 17분 줄었다. 그래도 아내가 남편보다 하루 2시간 넘게 더 쓴다.",
    basis=[M(7), M(8)])
add(id=I_(7), type="해석", importance=2, target="가사·돌봄의 시장 이전", direction="중립",
    statement="가사·돌봄을 민간 유료 서비스로 넘기는 흐름은 통계로 보이지 않는다. 가구당 가사서비스 지출은 월 1만~1만 5천 원 사이에 머문다. 공공 아이돌봄 이용 가구의 본인 부담은 월 35만 7천 원으로 소득 구간에 따라 크게 다르다.",
    basis=[M(17), M(18)])

# ---------- 세부 전망 (F) ----------
add(id=F_(1), type="전망", importance=3, forecast_status="진행 중", result=None,
    statement="2026년 말 노인장기요양보험 인정자는 130만 명 이상일 것이다.",
    due="2027-07-31", condition="장기요양 등급 판정 기준이 크게 바뀌지 않는다",
    method="국민건강보험공단 2026 노인장기요양보험 통계연보(2027년 6월 말 발간 예상)의 인정자 수 확인",
    basis=[M(9), E_(4)])
add(id=F_(2), type="전망", importance=2, forecast_status="진행 중", result=None,
    statement="2026년 가구주가 65세 이상인 1인가구는 260만 가구 이상일 것이다.",
    due="2027-10-31", condition="없음",
    method="국가데이터처 2026 인구주택총조사 등록센서스의 성·연령별 1인가구(KOSIS DT_1JC1517) 65세 이상 합계 확인",
    basis=[M(13)])
add(id=F_(3), type="전망", importance=2, forecast_status="진행 중", result=None,
    statement="2026년 12월 말 어린이집 이용 아동은 85만 명 아래일 것이다.",
    due="2027-04-30", condition="없음",
    method="교육부 2026 보육통계(12월 말 기준) 또는 한국사회보장정보원 집계의 어린이집 아동 수 확인",
    basis=[M(2), E_(6)])
add(id=F_(4), type="전망", importance=3, forecast_status="진행 중", result=None,
    statement="2026년 초등 3학년 방과후학교 참여율은 교육부 목표 60%에 못 미칠 것이다.",
    due="2027-03-31", condition="초3 방과후 이용권(연 50만 원)이 2026년 계획대로 지급된다",
    method="교육부의 2026년 초등돌봄·교육 실적 발표 또는 2027년 추진방안에 실린 초3 방과후 참여율 확인",
    basis=[M(5), E_(2)])
add(id=F_(5), type="전망", importance=2, forecast_status="진행 중", result=None,
    statement="2026년 아이돌봄서비스 대기 가구는 1만 가구 이상일 것이다.",
    due="2027-10-31", condition="지원 소득 기준 중위소득 250% 확대가 유지된다",
    method="2027년 국정감사 제출 자료 또는 성평등가족부 발표의 2026년 아이돌봄서비스 대기 가구 수 확인",
    basis=[M(15), E_(1), E_(3)])

# ---------- 메인 질문 시나리오 ----------
add(id=f"{Q}-F-101", type="전망", importance=3, forecast_status="진행 중", scenario="낙관", result=None,
    statement="2027년 말까지 학령기 아동과 노부모 돌봄에서 공공 몫이 더 커진다. 초3까지 학교 돌봄이 자리 잡고, 공적 장기요양 이용이 늘며, 공공 아이돌봄 대기가 줄어 가족이 맡던 시간 일부가 제도로 넘어간다.",
    milestones=[{"by": "2027-03", "text": "2026년 초3 방과후학교 참여율 60% 이상"},
                {"by": "2027-06", "text": "2026년 말 장기요양 인정자 130만 명 이상"},
                {"by": "2027-10", "text": "2026년 아이돌봄서비스 대기 가구 1만 가구 아래"}],
    due="2027-12-31", condition="초3 방과후 이용권 예산과 아이돌봄 소득 기준 확대가 2027년에도 유지된다",
    method="세 가지 중 두 가지 이상 충족 시 적중: (1) 2026년 초3 방과후 참여율 60% 이상 (2) 2026년 말 장기요양 인정자 130만 명 이상 (3) 2026년 아이돌봄 대기 가구 1만 가구 미만",
    basis=[M(5), M(9), M(15), E_(2)],
    signposts=[{"id": F_(4), "on_hit": "비관", "on_miss": "낙관"},
               {"id": F_(1), "on_hit": "낙관", "on_miss": "비관"},
               {"id": F_(5), "on_hit": "비관", "on_miss": "낙관"}])
add(id=f"{Q}-F-102", type="전망", importance=3, forecast_status="진행 중", scenario="비관", result=None,
    statement="2027년 말에도 학령기 아동과 노부모 돌봄은 가족과 공공이 나눠 맡는 경합 상태에 머문다. 공공 서비스는 대기와 참여 상한에 막히고, 집에서 받는 돌봄이 늘면서 가족이 메우는 시간이 줄지 않는다.",
    milestones=[{"by": "2027-03", "text": "2026년 초3 방과후학교 참여율 60% 미달"},
                {"by": "2027-06", "text": "장기요양 인정자 증가율이 65세 이상 1인가구 증가율에 못 미침"},
                {"by": "2027-10", "text": "2026년 아이돌봄서비스 대기 가구 1만 가구 이상"}],
    due="2027-12-31", condition="없음", method="낙관 조건 중 하나 이하 충족 시 적중",
    basis=[M(5), M(9), M(13), M(15)],
    signposts=[{"id": F_(4), "on_hit": "비관"}, {"id": F_(5), "on_hit": "비관"}, {"id": F_(2), "on_hit": "비관"}])

# R2: 이번 회차 백지 조사에서 다시 확인된 기록은 last_seen을 올린다
for _r in records:
    _r["last_seen"] = "R2"

# ---------- 공통 마무리: patches.jsonl 적용 → 검증 → records.jsonl ----------
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from validate import finish
finish(records, Path(__file__).parent)
