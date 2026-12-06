function readVerificationSnapshot(value) {
    try {
        const snapshot = typeof value === "string" ? JSON.parse(value) : value;
        return snapshot && typeof snapshot === "object" && !Array.isArray(snapshot) ? snapshot : null;
    } catch {
        return null;
    }
}

function renderVerificationSnapshot(doc) {
    const empty = '<p class="text-muted">Bản ghi này chưa có dữ liệu lưu để đối chiếu.</p>';
    const snapshot = readVerificationSnapshot(doc.form_snapshot);
    if (!snapshot) return empty;

    const e = wardUI.escape;
    const label = wardUI.label;
    const date = value => value ? frappe.datetime.str_to_user(value) : "";
    const subject = snapshot.subject_label || snapshot.household || snapshot.citizen;
    const fields = [
        [label(snapshot.beneficiary_type) || "Đối tượng", subject],
        ["Nội dung xác minh", label(snapshot.question_type)],
        ["Ngày dữ liệu cần xác minh", date(snapshot.fact_date)],
        ["Mã nhóm đối tượng", snapshot.target_group],
        ["Hiệu lực đề xuất từ", date(snapshot.proposed_from)],
        ["Hiệu lực đề xuất đến", date(snapshot.proposed_to)],
        ["Kết quả rà soát gốc", snapshot.eligibility_result],
    ].filter(([, value]) => value);
    const summary = fields.length ? `<dl class="ward-journey-meta">${fields.map(([name, value]) =>
        `<div><dt>${e(name)}</dt><dd>${e(value)}</dd></div>`).join("")}</dl>` : "";
    const note = (name, value) => value
        ? `<p><strong>${e(name)}</strong><br>${e(value).replace(/\r?\n/g, "<br>")}</p>` : "";
    const notes = [
        note("Lý do và nội dung cần đối chiếu", snapshot.request_note),
        note("Kết luận tại thời điểm ghi", [label(snapshot.conclusion), label(snapshot.verified_value)].filter(Boolean).join(" · ")),
        note("Nội dung kết luận", snapshot.finding),
        note("Căn cứ xác minh", snapshot.basis),
    ].join("");

    const assessment = readVerificationSnapshot(snapshot.classification_snapshot);
    const classification = assessment && Array.isArray(assessment.indicators)
        ? wardClassification.render({
            ...assessment,
            income: assessment.income ?? null,
            missing: Array.isArray(assessment.missing) ? assessment.missing : [],
        })
        : note("Kỳ đánh giá", snapshot.classification_period);
    return classification + summary + notes || empty;
}

frappe.ui.form.on("Verification History", {
    refresh(frm) {
        frm.fields_dict.ward_snapshot_view?.$wrapper.html('<div class="ward-form">' + renderVerificationSnapshot(frm.doc) + '</div>');
    },
});
