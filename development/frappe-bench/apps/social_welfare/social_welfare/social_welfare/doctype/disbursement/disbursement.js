frappe.ui.form.on("Disbursement", {
    refresh(frm) {
        const subject = frm.doc.citizen || frm.doc.household;
        const support = frm.doc.support_type === "IN_KIND"
            ? [frm.doc.quantity, frm.doc.item_description].filter(value => value != null && value !== "").join(" · ")
            : `${Number(frm.doc.amount || 0).toLocaleString("vi-VN")} ₫`;
        const summary = frm.is_new() ? "" : wardUI.overview({
            eyebrow: "Khoản chi",
            title: frm.doc.name,
            statusValue: frm.doc.status,
            description: "Đối chiếu người nhận và chứng từ với đợt đã phê duyệt.",
            meta: [
                {label: wardUI.label(frm.doc.beneficiary_type) || "Đối tượng nhận hỗ trợ", value: subject},
                {label: "Hình thức hỗ trợ", value: wardUI.label(frm.doc.support_type) || "—"},
                {label: frm.doc.support_type === "IN_KIND" ? "Số lượng và hiện vật" : "Số tiền", value: support || "—"},
                {label: "Đợt phê duyệt", value: frm.doc.approval_batch,
                    href: frm.doc.approval_batch && frappe.model.can_read("Approval Batch")
                        ? `/desk/approval-batch/${encodeURIComponent(frm.doc.approval_batch)}` : null},
            ],
        });
        if (!frm.is_new() && frm.doc.status === "PENDING" && (frappe.session.user === "Administrator" || frappe.user_roles.includes("Social Welfare Finance"))) {
            wardUI.mountActions(frm, [{label: "Xác nhận đã chi", kind: "primary", onClick: () => frappe.prompt([
                {fieldname: "payment_note", fieldtype: "Small Text", label: "Ghi chú xác nhận chi", reqd: 1},
                {fieldname: "receipt_file", fieldtype: "Attach", label: "Tệp biên nhận"},
            ], async values => {
                await frappe.call({method: "social_welfare.bulk.confirm_disbursement", args: {name: frm.doc.name, payment_note: values.payment_note, receipt_file: values.receipt_file}});
                frm.reload_doc();
            }, "Xác nhận chi trả", "Xác nhận")}], "Thao tác này ghi nhận việc chi trả đã thực hiện.", {title: "Xác nhận chi trả", summary});
        } else {
            wardUI.mountActions(frm, [], "", {summary});
        }
    },
});
