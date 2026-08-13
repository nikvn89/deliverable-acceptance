# v0.2.16
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

from genlayer import *
import hashlib
import json
import typing


class DeliverableAcceptance(gl.Contract):
    creator: str
    authorized_submitter: str
    title: str
    specification: str
    immutable_spec_hash: str
    submitter: str
    evidence_url: str
    submitted_at: str
    reviewed_snapshot: str
    snapshot_committed_at: str
    status: str
    verdict_reason: str
    failed_requirements: str
    resolved_at: str

    MAX_SPEC_LENGTH = 2000
    MAX_TITLE_LENGTH = 160
    MAX_URL_LENGTH = 1000
    MAX_SNAPSHOT_LENGTH = 6000

    def __init__(self, title: str, specification: str, authorized_submitter: str):
        clean_title = title.strip()
        clean_spec = specification.strip()
        clean_submitter = authorized_submitter.strip()

        if len(clean_title) == 0:
            raise gl.vm.UserError("Title is required")
        if len(clean_title) > self.MAX_TITLE_LENGTH:
            raise gl.vm.UserError("Title too long")
        if len(clean_spec) == 0:
            raise gl.vm.UserError("Specification is required")
        if len(clean_spec) > self.MAX_SPEC_LENGTH:
            raise gl.vm.UserError("Specification exceeds 2000 characters")
        if len(clean_submitter) == 0:
            raise gl.vm.UserError("Authorized submitter is required")

        self.creator = str(gl.message.sender_address)
        self.authorized_submitter = clean_submitter
        self.title = clean_title
        self.specification = clean_spec
        self.immutable_spec_hash = hashlib.sha256(clean_spec.encode("utf-8")).hexdigest()
        self.submitter = ""
        self.evidence_url = ""
        self.submitted_at = ""
        self.reviewed_snapshot = ""
        self.snapshot_committed_at = ""
        self.status = "OPEN"
        self.verdict_reason = ""
        self.failed_requirements = ""
        self.resolved_at = ""

    @gl.public.write
    def submit_deliverable(self, evidence_url: str) -> None:
        if self.status != "OPEN":
            raise gl.vm.UserError("Request is not open")

        sender = str(gl.message.sender_address)
        if sender.lower() != self.authorized_submitter.lower():
            raise gl.vm.UserError("Only the authorized submitter may submit")

        clean_url = evidence_url.strip()
        if len(clean_url) == 0:
            raise gl.vm.UserError("Evidence URL is required")
        if len(clean_url) > self.MAX_URL_LENGTH:
            raise gl.vm.UserError("Evidence URL too long")
        if not (clean_url.startswith("https://") or clean_url.startswith("http://")):
            raise gl.vm.UserError("Evidence URL must use http or https")

        self.submitter = sender
        self.evidence_url = clean_url
        self.submitted_at = str(gl.message_raw["datetime"])
        self.status = "SUBMITTED"

    def _normalise_snapshot(self, snapshot: str) -> str:
        if len(snapshot) <= self.MAX_SNAPSHOT_LENGTH:
            return snapshot

        try:
            parsed = json.loads(snapshot)
            facts = list(parsed.get("observed_facts", []))
            limits = list(parsed.get("limitations", []))

            while len(facts) + len(limits) > 0:
                parsed["observed_facts"] = facts
                parsed["limitations"] = limits
                candidate = json.dumps(parsed, sort_keys=True)
                if len(candidate) <= self.MAX_SNAPSHOT_LENGTH:
                    return candidate
                if len(facts) > len(limits):
                    facts.pop()
                else:
                    limits.pop()

            parsed["observed_facts"] = []
            parsed["limitations"] = []
            candidate = json.dumps(parsed, sort_keys=True)
            if len(candidate) <= self.MAX_SNAPSHOT_LENGTH:
                return candidate

            return json.dumps(
                {
                    "fetch_status": "FETCH_FAILED",
                    "source_url": self.evidence_url,
                    "summary": "Snapshot exceeded the on-chain size limit.",
                    "observed_facts": [],
                    "limitations": ["Snapshot too large to store"],
                },
                sort_keys=True,
            )
        except Exception:
            return json.dumps(
                {
                    "fetch_status": "FETCH_FAILED",
                    "source_url": self.evidence_url,
                    "summary": "Snapshot could not be normalised for storage.",
                    "observed_facts": [],
                    "limitations": ["Snapshot serialisation failed"],
                },
                sort_keys=True,
            )

    @gl.public.write
    def commit_reviewed_snapshot(self) -> None:
        if self.status != "SUBMITTED":
            raise gl.vm.UserError("Deliverable must be submitted first")

        evidence_url = self.evidence_url
        specification = self.specification
        title = self.title

        def build_candidate_snapshot() -> str:
            try:
                rendered = gl.nondet.web.render(evidence_url, mode="text")
                page_text = str(rendered)

                if len(page_text.strip()) == 0:
                    return json.dumps(
                        {
                            "fetch_status": "FETCH_FAILED",
                            "source_url": evidence_url,
                            "summary": "No readable public content was returned.",
                            "observed_facts": [],
                            "limitations": ["Empty rendered content"],
                        },
                        sort_keys=True,
                    )

                page_excerpt = page_text[:14000]
                prompt = f"""
You are creating a factual evidence snapshot for an on-chain deliverable acceptance review.

REQUEST TITLE:
{title}

LOCKED ACCEPTANCE SPECIFICATION:
{specification}

PUBLIC EVIDENCE URL:
{evidence_url}

RENDERED PUBLIC EVIDENCE:
{page_excerpt}

IMPORTANT:
You are NOT deciding whether this deliverable should be ACCEPTED or REJECTED.
Your task is only to describe factual information that can actually be observed in the submitted evidence.
Focus specifically on facts relevant to the locked acceptance specification.

Return JSON only using exactly this structure:
{{
  "fetch_status": "OK",
  "source_url": "{evidence_url}",
  "summary": "brief factual description of the evidence",
  "observed_facts": ["observable fact relevant to the specification"],
  "limitations": ["anything required by the specification that could not be reliably observed"]
}}

Rules:
1. Do not make the final ACCEPTED / REJECTED decision.
2. Do not invent functionality.
3. Do not assume something exists simply because the page claims that it exists.
4. Record only features or information that can reasonably be observed from the public evidence.
5. Treat unsupported marketing claims as claims, not verified functionality.
6. Mention limitations where evidence is ambiguous or cannot be inspected.
7. Keep the snapshot concise.
"""

                result = gl.nondet.exec_prompt(prompt, response_format="json")
                snapshot = {
                    "fetch_status": str(result.get("fetch_status", "OK")),
                    "source_url": evidence_url,
                    "summary": str(result.get("summary", "")),
                    "observed_facts": result.get("observed_facts", []),
                    "limitations": result.get("limitations", []),
                }
                return json.dumps(snapshot, sort_keys=True)
            except Exception:
                return json.dumps(
                    {
                        "fetch_status": "FETCH_FAILED",
                        "source_url": evidence_url,
                        "summary": "Public evidence could not be reliably fetched or rendered.",
                        "observed_facts": [],
                        "limitations": ["Evidence fetch/render failed"],
                    },
                    sort_keys=True,
                )

        snapshot = gl.eq_principle.prompt_comparative(
            build_candidate_snapshot,
            principle="""
Determine whether the two evidence snapshots describe materially equivalent observable facts about the same submitted deliverable.
The snapshots do NOT need identical wording.
They are equivalent only when:
1. Their fetch_status agrees.
2. They refer to the same submitted evidence URL.
3. Their material observable facts relevant to the acceptance specification do not conflict.
4. Differences in wording, ordering or summarization are acceptable.
5. If one snapshot says a required feature is clearly observable while another says that feature is absent, contradicted or unverifiable, they are NOT equivalent.
6. Limitations affecting a material acceptance requirement must not be ignored.
7. Never treat invented facts as equivalent merely to force consensus.
""",
        )

        snapshot = self._normalise_snapshot(snapshot)
        self.reviewed_snapshot = snapshot
        self.snapshot_committed_at = str(gl.message_raw["datetime"])
        self.status = "SNAPSHOT_COMMITTED"

    @gl.public.write
    def adjudicate(self) -> None:
        if self.status != "SNAPSHOT_COMMITTED":
            raise gl.vm.UserError("Reviewed snapshot must be committed first")

        specification = self.specification
        snapshot = self.reviewed_snapshot

        try:
            parsed_snapshot = json.loads(snapshot)
            fetch_status = str(parsed_snapshot.get("fetch_status", "FETCH_FAILED")).upper()
        except Exception:
            fetch_status = "FETCH_FAILED"

        if fetch_status != "OK":
            self.status = "REJECTED"
            self.verdict_reason = "Evidence could not be reliably fetched and reviewed; the contract fails closed."
            self.failed_requirements = "Evidence availability or inspectability"
            self.resolved_at = str(gl.message_raw["datetime"])
            return

        def adjudicate_candidate() -> typing.Any:
            prompt = f"""
You are adjudicating whether a submitted deliverable satisfies a locked acceptance specification.

LOCKED SPECIFICATION:
{specification}

CONSENSUS-COMMITTED REVIEWED EVIDENCE SNAPSHOT:
{snapshot}

IMPORTANT:
The snapshot above is the evidence that was committed on-chain by the previous consensus stage.
Judge ONLY from this committed snapshot.
Do NOT browse or fetch the Evidence URL again.
Do NOT assume functionality that is not supported by the snapshot.

Return JSON only:
{{
  "verdict": "ACCEPTED" or "REJECTED",
  "reason": "concise explanation grounded in the committed snapshot",
  "failed_requirements": "comma-separated failed or unverifiable requirements, or empty if accepted"
}}

Decision rules:
1. ACCEPTED only when every material requirement in the locked specification is supported by the reviewed snapshot.
2. REJECTED when one or more material requirements are missing.
3. REJECTED when the snapshot contradicts a material requirement.
4. REJECTED when a material requirement cannot be reliably verified from the snapshot.
5. Do not compensate for missing evidence by making assumptions.
"""
            result = gl.nondet.exec_prompt(prompt, response_format="json")
            verdict = str(result.get("verdict", "REJECTED")).upper()
            if verdict not in ("ACCEPTED", "REJECTED"):
                verdict = "REJECTED"
            return {
                "verdict": verdict,
                "reason": str(result.get("reason", "")),
                "failed_requirements": str(result.get("failed_requirements", "")),
            }

        def validate_adjudication(leaders_res) -> bool:
            if not isinstance(leaders_res, gl.vm.Return):
                return False
            try:
                leader_result = leaders_res.calldata
                leader_verdict = str(leader_result.get("verdict", "")).upper()
                if leader_verdict not in ("ACCEPTED", "REJECTED"):
                    return False

                leader_reason = leader_result.get("reason", "")
                if not isinstance(leader_reason, str) or len(leader_reason.strip()) == 0:
                    return False

                leader_failed = leader_result.get("failed_requirements", "")
                if not isinstance(leader_failed, str):
                    return False
                if leader_verdict == "REJECTED" and len(leader_failed.strip()) == 0:
                    return False

                validator_result = adjudicate_candidate()
                validator_verdict = str(validator_result.get("verdict", "")).upper()
                if validator_verdict not in ("ACCEPTED", "REJECTED"):
                    return False

                return leader_verdict == validator_verdict
            except Exception:
                return False

        result = gl.vm.run_nondet_unsafe(adjudicate_candidate, validate_adjudication)

        verdict = str(result.get("verdict", "REJECTED")).upper()
        if verdict not in ("ACCEPTED", "REJECTED"):
            verdict = "REJECTED"

        reason = str(result.get("reason", "")).strip()
        failed = str(result.get("failed_requirements", "")).strip()

        if len(reason) == 0:
            reason = "No rationale returned by consensus"

        if verdict == "REJECTED":
            if len(failed) == 0:
                failed = "Unspecified requirement not satisfied"
        else:
            failed = ""

        self.status = verdict
        self.verdict_reason = reason
        self.failed_requirements = failed
        self.resolved_at = str(gl.message_raw["datetime"])

    @gl.public.view
    def get_status(self) -> str:
        return self.status

    @gl.public.view
    def get_creator(self) -> str:
        return self.creator

    @gl.public.view
    def get_authorized_submitter(self) -> str:
        return self.authorized_submitter

    @gl.public.view
    def get_specification(self) -> str:
        return self.specification

    @gl.public.view
    def get_spec_hash(self) -> str:
        return self.immutable_spec_hash

    @gl.public.view
    def get_evidence_url(self) -> str:
        return self.evidence_url

    @gl.public.view
    def get_reviewed_snapshot(self) -> str:
        return self.reviewed_snapshot

    @gl.public.view
    def get_verdict_reason(self) -> str:
        return self.verdict_reason

    @gl.public.view
    def get_failed_requirements(self) -> str:
        return self.failed_requirements

    @gl.public.view
    def get_request_summary(self) -> str:
        return json.dumps(
            {
                "title": self.title,
                "creator": self.creator,
                "authorized_submitter": self.authorized_submitter,
                "submitter": self.submitter,
                "status": self.status,
                "spec_hash": self.immutable_spec_hash,
                "evidence_url": self.evidence_url,
                "submitted_at": self.submitted_at,
                "snapshot_committed_at": self.snapshot_committed_at,
                "resolved_at": self.resolved_at,
            },
            sort_keys=True,
        )
