# 사용자 설정 (프로필)

스킬은 누구에게나 같고, 사람마다 다른 것은 스킬 밖 설정 파일에 둔다. 스킬을 업데이트해도 설정은 그대로 남고, 내 문체 · 내부 정보 단어가 공개 저장소에 섞이지 않는다.

## 위치

`~/.config/velog-craft/config.json` (환경 변수 `VELOG_CRAFT_HOME` 으로 폴더를 바꿀 수 있다)

## 형식

```json
{
  "username": "my-velog-id",
  "voice": "/Users/me/notes/벨로그 문체.md",
  "terms": ["/Users/me/notes/공통-단어.txt"],
  "projects": [
    {
      "name": "사이드프로젝트",
      "match": ["side-project", "사이드프로젝트"],
      "terms": ["/Users/me/notes/사이드프로젝트/글감 지도.md"],
      "voice": "/Users/me/notes/사이드프로젝트/글 규칙.md"
    }
  ],
  "lint": { "off": [], "error": [], "warn": [] }
}
```

| 키 | 뜻 |
|---|---|
| `username` | 벨로그 아이디 (`@` 없이). `velog_api.py` · `snip.py counter` · `velocard` 의 기본값 |
| `voice` | 사용자 문체 파일. 있으면 스킬 기본값(`ref/voice.md`)보다 우선 |
| `terms` | 모든 글에 쓰는 단어 목록 |
| `projects[].match` | 원고 파일 경로에 이 글자가 들어 있으면 그 프로젝트로 본다 (한글 경로도 된다. macOS 의 NFD 파일 이름을 NFC 로 맞춰 비교한다) |
| `projects[].terms` | 그 프로젝트 글에만 쓰는 단어 목록. 검사기 `--project 이름` 으로도 고른다 |
| `projects[].voice` | 그 프로젝트 글에만 더하는 규칙 (선택) |
| `lint.off` | 끌 검사 이름 (`dash` `corner` `profanity` `italic` `cliche` `terms` `leak` `comment` `render` `embed` `bold` `lang` `checkbox` `http` `image` `wrap`) |
| `lint.error` | '고칠 것' 으로 올릴 검사 이름. 내 글에서는 꼭 고치는 문체 규칙(예: `dash`)을 여기에 둔다 |
| `lint.warn` | '확인할 것' 으로 내릴 검사 이름 |

경로에는 `~` 와 `$HOME` 을 쓸 수 있다.

## 단어 목록 파일

검사기는 걸린 줄을 '확인할 것'으로만 알린다. 지우라는 뜻이 아니다. 원문이 통째로 공개되니 코드 블록 · 인라인 코드 · HTML 태그 · 주석 안도 본다.

**`.txt`**: 한 줄에 정규식 하나. `#` 로 시작하면 주석.

```text
# 사업 규모
월\s?매출|고객\s?수
# 인프라
\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b
```

**`.md`**: 문서 안의 ```` ```velog-terms ```` 코드블록을 읽는다. '글에 쓰지 않는 것'을 사람이 읽는 문서로 관리하고 있다면, 그 문서에 블록을 붙여 두면 목록이 한 곳에만 있게 된다.

````markdown
## 글에 쓰지 않는 것
1. 고객사 이름 · 고객 수
...

```velog-terms
고객사\s?이름|고객\s?수
```
````

## 만들기와 점검

```bash
python3 scripts/velog_craft.py init --user my-velog-id --voice "~/notes/벨로그 문체.md"
python3 scripts/velog_craft.py project 사이드프로젝트 --match side-project --terms "~/notes/사이드프로젝트/글감 지도.md"
python3 scripts/velog_craft.py show      # 연결된 파일이 있는지, 단어 목록이 몇 줄인지
python3 scripts/velog_craft.py doctor    # node · 렌더 패키지 · 크롬 · 설정 파일 점검
```

설정 파일은 비밀값이 아니지만 내 파일 경로가 들어 있으니 공개 저장소에 올리지 않는다.
