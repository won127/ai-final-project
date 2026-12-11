# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import sys
from datetime import datetime

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []

    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        문자열 = 원값.strip()
        try:
            if 문자열.endswith("시간"):
                값 = round(float(문자열[:-2].strip()) * 60)
            elif 문자열.endswith("분"):
                값 = int(문자열[:-1].strip())
            else:
                값 = int(문자열)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 집계하기(남김):
    """분류별 합계, 건수, 최댓값을 한 번에 계산한다."""
    결과 = {}

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]

        결과[분류][0] += 값
        결과[분류][1] += 1

        if 값 > 결과[분류][2]:
            결과[분류][2] = 값

    return 결과


def 기간별_집계하기(남김, 시작일, 종료일):
    """시작일과 종료일 사이의 행만 골라 분류별 합계를 계산한다."""
    시작 = datetime.strptime(시작일, "%Y-%m-%d")
    종료 = datetime.strptime(종료일, "%Y-%m-%d")

    기간행 = []
    for 날짜, 분류, 값 in 남김:
        기록일 = datetime.strptime(날짜, "%Y-%m-%d")
        if 시작 <= 기록일 <= 종료:
            기간행.append((날짜, 분류, 값))

    return 집계하기(기간행), 기간행


def 기간_비교하기(남김, 설정, 첫째_시작, 첫째_종료, 둘째_시작, 둘째_종료):
    """두 기간의 분류별 합계를 비교해서 출력한다."""
    첫째, 첫째행 = 기간별_집계하기(남김, 첫째_시작, 첫째_종료)
    둘째, 둘째행 = 기간별_집계하기(남김, 둘째_시작, 둘째_종료)

    분류들 = sorted(set(첫째) | set(둘째))

    print("[기간 비교]")
    print("  기간 1: %s ~ %s (%d행)" % (첫째_시작, 첫째_종료, len(첫째행)))
    print("  기간 2: %s ~ %s (%d행)" % (둘째_시작, 둘째_종료, len(둘째행)))
    print()

    for 분류 in 분류들:
        첫째합계 = 첫째.get(분류, [0, 0, 0])[0]
        둘째합계 = 둘째.get(분류, [0, 0, 0])[0]
        차이 = 둘째합계 - 첫째합계
        부호 = "+" if 차이 >= 0 else ""
        print("  %-12s %10s %10s %10s %s" % (
            분류,
            format(첫째합계, ",") + 설정["단위"],
            format(둘째합계, ",") + 설정["단위"],
            부호 + format(차이, ",") + 설정["단위"],
            "증가" if 차이 > 0 else "감소" if 차이 < 0 else "동일"))


def 내보내기(집계결과, 설정, 경로="분석결과.csv"):
    """분류별 합계 · 건수 · 최댓값을 새 CSV 파일로 저장한다."""
    with open(경로, "w", encoding="utf-8-sig", newline="") as f:
        기록 = csv.writer(f)
        기록.writerow(["분류", "합계", "건수", "최댓값"])

        합계 = {분류: 값[0] for 분류, 값 in 집계결과.items()}
        for 분류 in sorted(합계, key=lambda k: -합계[k]):
            값 = 집계결과[분류]
            기록.writerow([분류, 값[0], 값[1], 값[2]])

    print("결과를 %s 파일로 저장했습니다." % 경로)


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    결과 = 집계하기(남김)

    print()
    print("[분류별 합계]")
    합계 = {분류: 값[0] for 분류, 값 in 결과.items()}
    for 분류 in sorted(합계, key=lambda k: -합계[k]):
        print("  %-12s %10s %s" %
              (분류, format(합계[분류], ","), 단위))

    print()
    print("[분류별 건수]")
    건수 = {분류: 값[1] for 분류, 값 in 결과.items()}
    for 분류 in sorted(건수, key=lambda k: -건수[k]):
        print("  %-12s %10s 건" %
              (분류, format(건수[분류], ",")))

    print()
    print("[분류별 최댓값]")
    최대 = {분류: 값[2] for 분류, 값 in 결과.items()}
    for 분류 in sorted(최대, key=lambda k: -최대[k]):
        print("  %-12s %10s %s" %
              (분류, format(최대[분류], ","), 단위))

    print()
    if len(남김) > 0:
        전체합 = sum(값 for 날짜, 분류, 값 in 남김)
        print("전체 평균: %.1f %s" %
              (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)

    if len(sys.argv) >= 2:
        기능 = sys.argv[1]

        if 기능 == "compare":
            if len(sys.argv) != 6:
                print("사용법: python main.py compare 첫째시작일 첫째종료일 둘째시작일 둘째종료일")
                return

            try:
                기간_비교하기(남김, 설정, sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
            except ValueError:
                print("날짜 형식은 YYYY-MM-DD로 입력하세요.")

        elif 기능 == "export":
            경로 = sys.argv[2] if len(sys.argv) >= 3 else "분석결과.csv"
            내보내기(집계하기(남김), 설정, 경로)

        else:
            print("사용할 수 있는 기능: compare, export")


if __name__ == "__main__":
    main()