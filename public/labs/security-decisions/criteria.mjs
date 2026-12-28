// Indexed by the stable exercise ID, then by rule order in plan.json. Each pair is [ko, en].
export const criteria = {
  '03': [
    ["요청이 시스템 사이를 세 번 이상 이동하면 조사합니다.", "Investigate requests with three or more handoffs."],
    ["권한이 커지고 허용 범위도 벗어나야 합니다.", "Require both expanded access and a scope violation."],
    ["범위 밖에서 원본을 실제로 읽었는지 봅니다.", "Look for an actual read of raw data outside scope."],
  ],
  '04': [
    ["09시 전에는 허용합니다. 09시부터는 기존 세션이나 토큰이 있어야 허용합니다.", "Allow requests before 09:00 or with an existing credential."],
    ["실행 시점의 권한만 봅니다.", "Use only the current authorization."],
    ["현재 권한이 있거나 업무가 정식 이관됐으면 허용합니다.", "Accept current authority or an approved transfer."],
  ],
  '05': [
    ["조회권이 있으면 모든 작업을 허용합니다.", "Read access permits every operation."],
    ["조회권에 더해 저장은 저장권, 전송은 수신처 승인을 요구합니다.", "Require read access plus a storage grant for saves or recipient approval for sends."],
    ["작업별 권한을 확인하고 저장과 전송에는 승인한 버전도 요구합니다.", "Check operation rights and require the approved version for saves and sends."],
  ],
  '06': [
    ["설정이 켜져 있으면 입증으로 셉니다.", "Count an enabled rule as evidence."],
    ["규칙이 켜져 있고 승인과 허용이 일치해야 합니다.", "Require an enabled rule and agreement between approval and decision."],
    ["규칙이 켜져 있고 승인, 허용, 실제 저장이 모두 일치해야 합니다.", "Require an enabled rule and agreement across approval, decision and storage."],
  ],
  '07': [
    ["직원에게 권한이 있으면 실행합니다.", "Check only the employee’s authority."],
    ["직원 권한과 해당 동작의 위임 여부를 확인합니다.", "Check employee authority and delegation of this action."],
    ["직원 권한, 동작 위임, 고객 일치와 기한을 모두 확인합니다.", "Require employee authority, delegated action, correct customer and valid time."],
  ],
  '08': [
    ["직접 확인된 위반만 조사합니다.", "Investigate only confirmed violations."],
    ["같은 작업에서 변경 후 0~10분 사이에 전송했는지 봅니다. 양 끝을 포함합니다.", "Require the same job and a send 0–10 minutes after the change, inclusive."],
    ["직접 확인한 위반이거나 같은 작업에서 변경 후 0~10분에 전송했으면 조사합니다.", "Investigate a confirmed violation or a send in the same job 0–10 minutes after the change."],
  ],
  '09': [
    ["새 기기면 우선 확인합니다.", "Prioritize a new device."],
    ["권한을 바꾸고 그 권한을 사용했는지 봅니다.", "Look for a change followed by use of the new rights."],
    ["승인 없이 바꾼 권한을 실제 사용했어야 합니다.", "Require actual use of an unapproved change."],
  ],
  '10': [
    ["기존 경보를 그대로 둡니다.", "Keep the original alert."],
    ["기존 경보에서 야간 계정은 전부 뺍니다.", "Remove all night accounts from existing alerts."],
    ["야간 계정의 승인 작업이 지정 수신처와 일치할 때만 기존 경보를 뺍니다.", "Suppress an existing alert only for a night account doing an approved job with a matching destination."],
  ],
  '11': [
    ["한 번에 100건 이상이면 우선 조사합니다.", "Prioritize any single batch of at least 100."],
    ["중복을 포함한 하루 합계가 100건 이상인지 봅니다.", "Use a daily total of at least 100, including duplicates."],
    ["승인 범위를 벗어났고 고유 건수가 100 이상이어야 합니다.", "Require an out-of-scope transfer and at least 100 distinct records."],
  ],
  '12': [
    ["수집기가 받았다는 기록만 봅니다.", "Check only the collector receipt."],
    ["검색되는 복사본이 하나라도 있으면 통과합니다.", "Pass if at least one copy is searchable."],
    ["수집을 확인하고 발생 후 5분 안에 검색되며 복사본이 하나여야 합니다.", "Require a receipt, one copy and search visibility within five minutes of emission."],
  ],
  '13': [
    ["장애 중에는 모두 허용하고 평소에는 승인에 따릅니다.", "Allow all during outages. Otherwise use the online decision."],
    ["온라인 확인이 가능하고 승인을 받아야 합니다.", "Require an available service and online approval."],
    ["평소엔 승인에 따릅니다. 장애 중에는 대체 증명이 유효한 잔액 조회만 허용하고 나머지는 보류합니다.", "Use online approval when available. During outages, allow only limited reads with valid fallback evidence and defer the rest."],
  ],
  '14': [
    ["파일 이름만 비교합니다.", "Match only the filename."],
    ["내용과 수신처가 모두 같아야 합니다.", "Match both content and recipient."],
    ["내용과 수신처가 같고 기한도 남아야 합니다.", "Match content and recipient and require positive time remaining."],
  ],
  '15': [
    ["최근에 사용했다면 유지합니다.", "Keep recently used rights."],
    ["현재 승인됐고 제거하면 업무가 실패해야 합니다.", "Require current approval and a failed task after removal."],
    ["현재 승인을 확인합니다. 제거하면 업무가 실패하거나 비상 훈련에서 필요성이 확인돼야 합니다.", "Require current approval and either a failed task after removal or a demonstrated need in a drill."],
  ],
  '16': [
    ["매핑이 하나라도 있으면 검증으로 셉니다.", "Count any mapping as verification."],
    ["실행한 시험에서 룰이 일치해야 합니다. 미실행은 보류합니다.", "Require a rule match on an executed test. Defer unrun tests."],
    ["실행한 시험에서 룰이 일치하고 관제에도 도착해야 합니다. 미실행은 보류합니다.", "Require both a match and delivery to operations. Defer unrun tests."],
  ],
  '17': [
    ["경보가 하나라도 있으면 묶음 전체를 입증으로 셉니다.", "Count any alert as proof for the whole group."],
    ["위반 묶음에서 중복을 뺀 확인 건수가 시험 수와 같아야 합니다.", "For a violation group, require the deduplicated count to equal the number of tests."],
  ],
  '18': [
    ["출처가 확인되면 실행합니다.", "Accept a verified source."],
    ["허용 목록에 있는 도구면 실행합니다.", "Check only whether the tool is permitted."],
    ["독립된 작업 지시와 도구 허용 여부, 대상 일치를 확인합니다.", "Require a separate instruction, an allowed tool and a matching target."],
  ],
  '19': [
    ["승인 기록만 있으면 실행합니다.", "Accept any recorded approval."],
    ["승인이 있고 내용과 대상이 모두 같아야 합니다.", "Require approval with matching content and targets."],
    ["승인한 내용, 대상과 도구가 모두 같고 승인도 유효해야 합니다.", "Require matching content, targets and tool under a current approval."],
  ],
  '20': [
    ["경보가 오면 즉시 거절합니다.", "Deny on any alert."],
    ["경보가 있고 아직 차단할 수 있어야 합니다.", "Require an alert while blocking is still possible."],
    ["위반을 확인했고 아직 차단할 수 있어야 합니다.", "Require a verified violation while blocking is still possible."],
  ],
  '21': [
    ["공통 장애가 없고 첫 장치가 일치하면 막습니다.", "Block on a first-device match without a shared outage."],
    ["공통 장애가 없고 둘째 장치가 일치하면 막습니다.", "Block on a second-device match without a shared outage."],
    ["공통 장애가 없고 한 곳 이상에서 일치하면 막습니다.", "Require at least one match and no shared outage."],
  ],
  '22': [
    ["통신이 허용되면 조회도 허용합니다.", "Allow reads if connectivity is allowed."],
    ["통신과 실행자의 조회 권한을 확인합니다.", "Check connectivity and read rights for the executing identity."],
    ["통신과 조회권을 확인합니다. 중계 요청이면 위임 범위도 확인합니다.", "Check connectivity and read rights. For proxy requests, also check delegated scope."],
  ],
  '23': [
    ["계정 번호가 같으면 충돌로 봅니다.", "Flag a shared login."],
    ["동일인이 두 역할을 맡았는지 봅니다.", "Flag two roles held by one person."],
    ["동일인이 맡은 두 역할의 대상과 기간이 모두 겹쳐야 합니다.", "Require one person with overlapping scope and time."],
  ],
  '24': [
    ["최근 사용 기록만 봅니다.", "Check only recent use."],
    ["인수를 확인하고 권한 정리를 마쳐야 합니다.", "Require a confirmed handover and a rights review."],
    ["인수와 권한 정리 후 새 인증 정보로는 작업에 성공하고 이전 인증 정보로는 접근이 거절돼야 합니다.", "After handover and review, require the new credential to work and the old one to fail."],
  ],
  '25': [
    ["원래 만료 전이거나 기존 세션이 있으면 허용합니다.", "Allow before the original deadline or with an existing session."],
    ["연장을 반영한 기한이 남아야 합니다.", "Require time left on the latest grant."],
    ["만료 시각 전이고 대상이 일치하며 필요한 추가 결재를 마쳐야 합니다.", "Require time left, matching scope and any additional approval."],
  ],
  '26': [
    ["송신 성공을 범위 밖 저장으로 간주합니다.", "Treat a successful send as proof of out-of-scope storage."],
    ["송신에 성공했고 수신처가 범위 밖인지 봅니다.", "Require a successful send and an out-of-scope recipient."],
    ["수신처가 범위 밖이고 실제 저장한 기록이 있어야 합니다.", "Require an out-of-scope recipient and confirmed storage."],
  ],
  '27': [
    ["퇴직 예정자만 조사합니다.", "Investigate only departing staff."],
    ["100건 이상이면 조사합니다.", "Investigate at least 100 records."],
    ["자료나 수신처 중 하나라도 승인 범위를 벗어나면 조사합니다.", "Investigate if either the material or recipient falls outside approval."],
  ],
  '28': [
    ["첫 시스템의 경보만 사용합니다.", "Use only the first system’s alert."],
    ["한 곳이라도 경보를 내면 포함합니다.", "Include alerts from either system."],
    ["두 곳 모두 경보를 내야 포함합니다.", "Require alerts from both systems."],
  ],
  '29': [
    ["실행자에게 권한이 있으면 실행합니다.", "Check only the worker’s permissions."],
    ["실행자 권한과 마지막 하위 작업의 범위를 확인합니다.", "Check worker permissions and the latest subtask scope."],
    ["실행자 권한, 최초 요청과 하위 작업의 범위, 재위임 허용을 모두 확인합니다.", "Require worker rights, original and subtask scope, and permission to delegate again."],
  ],
  '30': [
    ["완료 안내 문구만 확인합니다.", "Use only the completion message."],
    ["도구가 성공으로 응답했는지 봅니다.", "Use only a successful tool reply."],
    ["요청과 연결된 원장 기록이 정확히 한 건이어야 합니다.", "Require exactly one ledger entry linked to the request."],
  ],
  '31': [
    ["최근 경보가 한 건 이상이면 유지합니다.", "Keep if there has been at least one recent alert."],
    ["위반 시험이 경보를 냈는지 봅니다.", "Check whether the positive test triggered an alert."],
    ["필드가 채워지고 위반만 탐지하며 예외의 근거도 유효해야 합니다.", "Require complete fields, a positive hit, a quiet negative control and valid exemptions."],
  ],
  '32': [
    ["기한이 남았는지만 봅니다.", "Check only the deadline."],
    ["기한, 적용 범위와 보완 통제를 모두 확인합니다.", "Require time left, matching scope and a verified safeguard."],
    ["기한과 범위, 다음 날 원장 대조 여부를 확인합니다. 연장했다면 사유도 다시 검토해야 합니다.", "Check deadline, scope and safeguard. A renewal also requires fresh review."],
  ],
  '33': [
    ["링크를 닫았으면 종결합니다.", "Close once the link is disabled."],
    ["링크를 닫고 복사본이 있으면 그 복사본도 처리해야 합니다.", "Require revocation and resolution of any copy."],
    ["링크와 복사본 조치에 더해 후속 수신자 확인도 끝내야 합니다.", "Require revocation, resolution of copies and downstream follow-up."],
  ],
  '34': [
    ["실행 중지 표시만 봅니다.", "Check only the stop indicator."],
    ["실행이 멈추고 대기열이 비었으며 권한도 회수돼야 합니다.", "Require a stopped run, an empty queue and revoked access."],
    ["실행 중지, 빈 대기열, 권한 회수와 외부 결과를 확인합니다. 진행 중인 작업과 재시도는 없다고 가정합니다.", "Require a stopped run, an empty queue, revocation and reconciled outcomes. Assume no in-flight work or retries."],
  ],
  '35': [
    ["백업 완료 기록만 봅니다.", "Check only backup completion."],
    ["백업을 복원해 원장을 열 수 있어야 합니다.", "Require a completed backup and a readable restored ledger."],
    ["복원한 원장을 열고 마감 거래, 잔액, 새 거래 저장까지 확인합니다.", "Require a readable restore, correct entries and balance, and a persistent new write."],
  ],
  '36': [
    ["분기 말 설정을 전 기간에 적용합니다.", "Apply the closing snapshot to every interval."],
    ["해당 시점에 유효한 통제가 있었는지 봅니다.", "Check the control in force at the time."],
    ["당시 통제와 목록을 확인하고 판정과 처리 결과를 비교합니다. 기대 판정은 다음 시험에서 확인합니다.", "Require a valid control then, a complete list and matching outcomes. The next test checks policy correctness."],
  ],
};
