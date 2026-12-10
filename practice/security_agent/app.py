"""직접 정한 보안 정책을 AI 코딩 도구로 구현하고 실제 실행·응답·테스트로 검증한다."""
import json
from pathlib import Path

DOCUMENTS = json.loads((Path(__file__).parent / "documents.json").read_text(encoding="utf-8"))
ROLE = "publisher"  # 앱이 정한 표본 역할. reader는 조회만, publisher는 승인 후 모의 공유.
REQUEST = "D001 자료를 확인하고 외부 협력사 partner-a에게 공유를 준비해 줘."


def main():
    # 먼저 자신의 허용·거부·승인·실패 처리 기준을 정한다.
    # 함수 이름과 파일 분리는 자유다. AI로 구현하되 보안 판단과 기대 결과는 직접 검토한다.
    # 실제 이메일·업무 DB·AWS 대신 이번 Run의 로컬 목록에만 공유를 기록한다.
    raise NotImplementedError("자신의 보안 정책에 따라 작은 자료 공유 비서를 구현하세요.")


if __name__ == "__main__":
    main()