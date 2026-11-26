# Git 협업 규칙

## 원칙
- main 브랜치에는 직접 올리지 않는다. (A-3 첫 커밋만 예외)
- 작업마다 브랜치를 만들고, Pull Request(PR)로 올린다.
- 다른 팀원 1명이 검토(Approve)한 뒤 Merge 한다.

## 브랜치 이름
- docs/내용 , infra/내용 , feature/내용 , fix/내용

## 커밋 메시지
- 형식: `종류: 한 줄 설명`
- 종류: feat(기능) / fix(수정) / docs(문서) / test(테스트) / chore(기타)
- 예: `docs: 라이선스 확인 결과 반영`

## PR 한 사이클
```bash
git checkout main && git pull        # 1. 최신 main 받기
git checkout -b docs/내용             # 2. 내 브랜치 만들기
# (파일 수정)
git add 파일                          # 3. 바뀐 파일 담기
git commit -m "docs: 설명"           # 4. 기록 남기기
git push -u origin docs/내용          # 5. GitHub 에 올리기
# 6. GitHub 에서 Compare & pull request -> 리뷰어 지정 -> 승인 후 Merge
git checkout main && git pull        # 7. Merge 된 결과 받기
```

## 충돌
- 같은 파일의 같은 줄을 둘이 고치면 충돌이 난다.
- git pull 후 충돌 표시(`<<<<<<<`, `=======`, `>>>>>>>`)를 열어 남길 내용을 정하고 저장한 뒤 다시 커밋한다.
- 모르면 팀에 바로 묻는다.

## 리뷰어
- 내가 만든 PR은 다른 팀원 1명 이상이 승인한 뒤 Merge 한다.

## 올리면 안 되는 것
- `.env` (비밀번호, API 키)
- `nginx/certs/` 의 인증서 키
- `.gitignore`에 이미 들어 있으며, `git status`로 확인한다.
