# 알림 모듈(Python) 컨테이너. 외부 라이브러리가 없으므로 pip install 이 필요 없다.
FROM python:3.12-slim
WORKDIR /app
COPY storealert/ ./storealert/
ENV PYTHONUNBUFFERED=1
CMD ["python", "-m", "storealert", "watch"]
