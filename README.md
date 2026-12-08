# Seoul Weather API

기상청 공공데이터 API를 활용해 서울/노원구 날씨 정보를 조회하고 Raspberry Pi GPIO 또는 로컬 서버 연동을 실험한 프로젝트입니다.

## 프로젝트 구조

```text
weather-api/
├── seoul.py
├── itscseoul.py
├── seoulfinal.py
├── LICENSE
└── README.md
```

## API 키 설정

공공데이터 API 키는 소스 코드에 직접 넣지 않습니다. 공공데이터포털에서 키를 발급한 뒤 `KMA_SERVICE_KEY` 환경변수로 설정합니다.

Linux / Raspberry Pi:

```bash
export KMA_SERVICE_KEY='YOUR_NEW_SERVICE_KEY'
```

Windows PowerShell:

```powershell
$env:KMA_SERVICE_KEY='YOUR_NEW_SERVICE_KEY'
```

`itscseoul.py`에서 날씨 데이터를 보낼 서버 주소를 바꾸려면 선택적으로 `WEATHER_SERVER_URL`도 설정할 수 있습니다.

```bash
export WEATHER_SERVER_URL='http://127.0.0.1:5000/update_weather_data'
```

allbase 서버에서 `ALLBASE_API_TOKEN`을 켰다면 같은 값을 `ALLBASE_API_TOKEN` 환경변수로 설정하세요. 그러면 `X-Allbase-Token` 헤더를 붙여 보냅니다(설정하지 않으면 헤더 없이 보냅니다).

## 주요 의존성

실행에 필요한 패키지는 `requirements.txt`에 있습니다(`RPi.GPIO`는 Raspberry Pi(ARM)에서만 설치됩니다).

```bash
pip install -r requirements.txt
```

Raspberry Pi에서는 `RPi.GPIO` 설치/지원 여부를 사용 중인 Raspberry Pi OS 환경에 맞게 확인해야 합니다.

## 실행

```bash
python seoulfinal.py
```

또는:

```bash
python itscseoul.py
```

## 데이터 출처

- 기상청 단기예보/육상예보 API
- 공공데이터포털: https://www.data.go.kr
- API 예시: https://www.data.go.kr/data/15084084/openapi.do

기상청 API 데이터는 이 저장소의 MIT License와 별개로 공공데이터포털 및 제공기관의 이용 조건을 따릅니다.

## 라이선스

AIN108이 작성한 이 저장소의 소스 코드는 MIT License로 배포합니다. 자세한 내용은 `LICENSE`를 참고하십시오. 외부 API 데이터와 Python 라이브러리는 각각의 별도 이용 조건 및 라이선스를 따릅니다.

## 개발자

- GitHub: [@AIN108](https://github.com/AIN108)
- Notion 프로젝트: https://app.notion.com/p/2c5f6964be618018888bd5c391ebd558
