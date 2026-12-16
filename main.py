# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python main.py           전체 요약 + 분류별 집계를 summary.csv 로 저장
    python main.py 수영      전체 요약 + 「수영」 하나만 찾아 요약

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import sys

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

        원값 = 원값.strip()
        try:
            if 원값.endswith("시간"):
                # "1.9시간" → 1.9 × 60 = 114 분
                값 = round(float(원값[:-2]) * 60)
            elif 원값.endswith("분"):
                # "55분" → 55 분
                값 = int(원값[:-1])
            else:
                값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값] 을 한 번에 구한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]       # [합계, 건수, 최댓값]
        결과[분류][0] = 결과[분류][0] + 값
        결과[분류][1] = 결과[분류][1] + 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    묶음 = 묶기(남김)
    표_찍기("분류별 합계", {k: v[0] for k, v in 묶음.items()}, 단위)
    표_찍기("분류별 건수", {k: v[1] for k, v in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {k: v[2] for k, v in 묶음.items()}, 단위)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 찾기(남김, 찾을_분류, 단위):
    """분류 이름 하나로 그 분류의 행만 골라 건수 · 합계 · 평균 · 최댓값을 찍는다."""
    print()
    print("[찾기: %s]" % 찾을_분류)
    고른것 = [값 for 날짜, 분류, 값 in 남김 if 분류 == 찾을_분류]
    if len(고른것) == 0:
        있는것 = sorted(묶기(남김))
        print("  「%s」 기록이 없습니다. 있는 분류: %s" % (찾을_분류, " · ".join(있는것)))
        return 고른것
    print("  건수     %10s 건" % format(len(고른것), ","))
    print("  합계     %10s %s" % (format(sum(고른것), ","), 단위))
    print("  평균     %10.1f %s" % (sum(고른것) / len(고른것), 단위))
    print("  최댓값   %10s %s" % (format(max(고른것), ","), 단위))
    return 고른것


def 내보내기(남김, 경로, 단위):
    """분류별 합계 · 건수 · 최댓값을 CSV 파일로 저장한다. (엑셀에서 한글이 깨지지 않게 utf-8-sig)"""
    묶음 = 묶기(남김)
    with open(경로, "w", encoding="utf-8-sig", newline="") as f:
        쓰개 = csv.writer(f)
        쓰개.writerow(["분류", "합계(%s)" % 단위, "건수", "최댓값(%s)" % 단위])
        for 분류 in sorted(묶음, key=lambda k: -묶음[k][0]):
            합계, 건수, 최대 = 묶음[분류]
            쓰개.writerow([분류, 합계, 건수, 최대])
    print()
    print("분류별 집계를 %s 에 저장했습니다 (%d 줄)" % (경로, len(묶음)))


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

    if len(sys.argv) > 1:
        찾기(남김, sys.argv[1], 설정["단위"])
    else:
        내보내기(남김, "summary.csv", 설정["단위"])


if __name__ == "__main__":
    main()
