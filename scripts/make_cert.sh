#!/bin/sh
# 실습용 자체 서명 인증서를 만든다. (브라우저에 '안전하지 않음' 경고가 뜨는 것이 정상)
set -e
mkdir -p nginx/certs
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout nginx/certs/server.key -out nginx/certs/server.crt \
  -subj "/CN=localhost"
echo "만들었습니다: nginx/certs/server.crt, server.key  (Git에 올리지 마세요)"
