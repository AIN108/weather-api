import os
import time
from datetime import datetime, timedelta
import xml.etree.ElementTree as ET

import requests
import schedule
import RPi.GPIO as GPIO


GPIO.cleanup()

time_pins = [17, 27, 22, 5]
weather_pins = [6, 13, 19, 26]

GPIO.setmode(GPIO.BCM)
GPIO.setup(time_pins, GPIO.OUT)
GPIO.setup(weather_pins, GPIO.OUT)
GPIO.output(time_pins, GPIO.LOW)
GPIO.output(weather_pins, GPIO.LOW)

service_key = os.getenv("KMA_SERVICE_KEY")
if not service_key:
    raise RuntimeError(
        "KMA_SERVICE_KEY 환경변수가 설정되지 않았습니다. "
        "공공데이터포털에서 새 키를 발급한 뒤 환경변수로 설정하세요."
    )

url = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtFcst"
nx = 61
ny = 127
server_url = os.getenv(
    "WEATHER_SERVER_URL",
    "http://192.168.43.93:5000/update_weather_data",
)
# allbase 서버에서 ALLBASE_API_TOKEN을 켰을 때만 같은 값을 설정한다. 앞뒤 공백·줄바꿈은 제거하고,
# 비어 있거나 공백뿐이면 헤더를 보내지 않는다.
allbase_token = (os.getenv("ALLBASE_API_TOKEN") or "").strip()
server_headers = {"X-Allbase-Token": allbase_token} if allbase_token else None


def interpret_sky_and_pty(sky, pty):
    if pty == 1:
        return "비옴"
    if pty == 2:
        return "비/눈옴"
    if pty == 3:
        return "눈옴"
    if pty == 5:
        return "빗방울"
    if pty == 6:
        return "빗방울눈날림"
    if pty == 7:
        return "눈날림"
    if pty == 0:
        if sky == 1:
            return "맑음"
        if sky == 3:
            return "구름많음"
        if sky == 4:
            return "흐림"
    return "알 수 없음"


def latest_base_datetime(now):
    """조회 가능한 가장 최근 초단기예보 발표 시각(base_date, base_time)을 돌려준다.

    초단기예보는 매시 30분에 발표되고 약 45분 뒤부터 조회된다고 보고, (now - 45분) 이전의
    가장 최근 HH30을 고른다. 날짜도 같은 시각에서 뽑으므로 자정 직후에는 전날 발표분이 된다.
    (이 규칙은 공식 활용가이드로 확인하지 못했다. PR 본문 참고)
    """
    available = now - timedelta(minutes=45)
    if available.minute < 30:
        available -= timedelta(hours=1)
    base = available.replace(minute=30, second=0, microsecond=0)
    return base.strftime("%Y%m%d"), base.strftime("%H%M")


def get_weather():
    now = datetime.now()
    base_date, base_time = latest_base_datetime(now)

    params = {
        "serviceKey": service_key,
        "numOfRows": "100",
        "pageNo": "1",
        "dataType": "XML",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny,
    }

    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    root = ET.fromstring(response.content)

    # 오류 응답(키 오류·트래픽 초과·NO_DATA 등)이면 LED와 서버 데이터를 바꾸지 않고 다음 주기를 기다린다.
    result_code = root.findtext(".//resultCode")
    if root.tag == "OpenAPI_ServiceResponse" or (result_code is not None and result_code != "00"):
        message = root.findtext(".//resultMsg") or root.findtext(".//returnAuthMsg") or "알 수 없는 오류"
        print(f"기상청 API 오류 응답 (resultCode={result_code}): {message}")
        return

    temperature = None
    humidity = None
    sky_value = None
    pty_value = None
    precipitation = None
    snowfall = None

    # 초단기예보는 같은 항목을 예보 시각(fcstDate·fcstTime)별로 여러 개 돌려준다.
    # 응답 순서에 기대지 않고 항목마다 가장 이른 예보 시각의 값(지금에 가장 가까운 값)을 쓴다.
    earliest = {}
    for item in root.findall(".//item"):
        category_node = item.find("category")
        value_node = item.find("fcstValue")
        if category_node is None or value_node is None:
            continue
        when = (item.findtext("fcstDate") or "", item.findtext("fcstTime") or "")
        if category_node.text not in earliest or when < earliest[category_node.text][0]:
            earliest[category_node.text] = (when, value_node.text)

    for category, (_, value) in earliest.items():
        if category == "T1H":
            temperature = value
        elif category == "REH":
            humidity = value
        elif category == "SKY" and value is not None:
            sky_value = int(value)
        elif category == "PTY" and value is not None:
            pty_value = int(value)
        elif category == "RN1":
            precipitation = value
        elif category == "SNO":
            snowfall = value

    final_sky_status = interpret_sky_and_pty(sky_value, pty_value)
    print("노원구 날씨 업데이트를 시작합니다...")
    print(f"현재 시간: {now.strftime('%H%M')}")
    print(f"기온: {temperature if temperature is not None else '데이터 없음'}°C")
    print(f"습도: {humidity if humidity is not None else '데이터 없음'}%")
    print(f"날씨 상태: {final_sky_status}")

    if pty_value in [1, 2]:
        print(f"강수량: {precipitation}mm" if precipitation else "강수량 데이터 없음")
    elif pty_value in [3, 6, 7]:
        print(f"적설량: {snowfall}cm" if snowfall else "적설량 데이터 없음")

    GPIO.output(weather_pins, GPIO.LOW)
    if final_sky_status == "맑음":
        GPIO.output(weather_pins[2], GPIO.HIGH)
    elif final_sky_status == "구름많음":
        GPIO.output(weather_pins[0], GPIO.HIGH)
    elif final_sky_status == "흐림":
        GPIO.output(weather_pins[1], GPIO.HIGH)
    else:
        GPIO.output(weather_pins[3], GPIO.HIGH)

    data = {
        "temperature": temperature,
        "humidity": humidity,
        "weather": final_sky_status,
        "precipitation": precipitation,
        "snowfall": snowfall,
    }

    try:
        post_response = requests.post(server_url, json=data, headers=server_headers, timeout=15)
        if post_response.status_code == 200:
            print("서버로 데이터 전송 성공:", data)
        else:
            print("서버로 데이터 전송 실패:", post_response.status_code)
    except requests.RequestException as exc:
        print("데이터 전송 중 오류 발생:", exc)


def check_time_signal():
    current_hour = datetime.now().hour

    if 0 <= current_hour < 6:
        time_signal = 1
    elif 6 <= current_hour < 12:
        time_signal = 2
    elif 12 <= current_hour < 18:
        time_signal = 3
    else:
        time_signal = 4

    GPIO.output(time_pins, GPIO.LOW)
    GPIO.output(time_pins[time_signal - 1], GPIO.HIGH)


def safe_get_weather():
    """네트워크·응답 오류 한 번으로 상시 구동 루프가 종료되지 않도록 기록 후 다음 주기에 재시도한다."""
    try:
        get_weather()
    except (requests.RequestException, ET.ParseError, ValueError) as exc:
        print("날씨 조회 실패, 다음 주기에 다시 시도합니다:", exc)


try:
    safe_get_weather()
    check_time_signal()
    schedule.every(1).minutes.do(safe_get_weather)
    # 6시간 주기는 시작 시각 기준이라 0·6·12·18시 경계에서 최대 6시간 늦게 바뀐다. 매분 확인한다(GPIO 출력만 함).
    schedule.every(1).minutes.do(check_time_signal)

    while True:
        schedule.run_pending()
        time.sleep(1)
finally:
    GPIO.output(time_pins, GPIO.LOW)
    GPIO.output(weather_pins, GPIO.LOW)
    GPIO.cleanup()
