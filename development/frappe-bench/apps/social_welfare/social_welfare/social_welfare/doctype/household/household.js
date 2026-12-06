// Copyright (c) 2026, Student Project and contributors
// For license information, please see license.txt

frappe.ui.form.on("Household", {
	before_save(frm) {
		if (frm.is_new()) frm.doc.create_head_member = 1;
	},
	setup(frm) {
		frm.set_query("residential_group_ref", () => ({filters: {is_active: 1}}));
		frm.set_query("head_citizen", () => ({
			filters: {
				household: frm.is_new() ? "" : frm.doc.name,
			},
		}));
	},
	render_members(frm) {
		const field = frm.fields_dict.member_list;
		if (!field) return;
		if (frm.is_new()) {
			frm.toggle_display("member_list", false);
			return;
		}
		if (!frappe.model.can_read("Citizen")) {
			frm.toggle_display("member_list", false);
			return;
		}
		frm.toggle_display("member_list", true);
		const household = frm.doc.name;
		field.$wrapper.html('<p class="text-muted">Đang tải danh sách thành viên…</p>');
		frappe.call({method: "social_welfare.api.household_members", args: {household}}).then(({message: members}) => {
			if (frm.doc.name !== household) return;
			const e = frappe.utils.escape_html;
			if (!members.length) {
				field.$wrapper.html('<p class="text-muted">Hộ này chưa có thành viên.</p>');
				return;
			}
			field.$wrapper.html(`<div class="table-responsive ward-results"><table class="table ward-results-table">
				<thead><tr><th scope="col">Công dân</th><th scope="col">Quan hệ với chủ hộ</th><th scope="col">Ngày sinh</th></tr></thead>
				<tbody>${members.map(member => `<tr>
					<td><a href="/desk/citizen/${encodeURIComponent(member.name)}">${e(member.full_name)}</a>
						<br><small class="text-muted">${e(member.name)}${member.is_head ? " · Chủ hộ" : ""}${Number(member.is_archived) ? " · Đã lưu trữ" : ""}</small></td>
					<td>${e(window.wardUI?.label(member.relationship) || member.relationship || "")}</td>
					<td>${member.date_of_birth ? e(frappe.datetime.str_to_user(member.date_of_birth)) : "—"}</td>
				</tr>`).join("")}</tbody></table></div>`);
		}).catch(() => {
			field.$wrapper.html('<p class="text-muted">Không tải được danh sách thành viên.</p>');
		});
	},
	refresh(frm) {
		frm.toggle_display("head_citizen", !frm.is_new());
		frm.trigger("render_members");
		window.wardTargets?.render(frm, "Household");
		if (frm.is_new()) {
			wardUI.mountActions(frm, []);
			frm.set_intro("Nhập thông tin chủ hộ và thông tin hộ, rồi lưu. Hệ thống sẽ tạo công dân Chủ hộ làm thành viên đầu tiên.", "blue");
			frm.fields_dict.classification_history.$wrapper.html('<p class="text-muted">Lưu hồ sơ hộ trước khi thêm lịch sử phân loại.</p>');
			return;
		}
		frm.set_intro(frm.doc.head_citizen
			? "Chủ hộ đã được liên kết với hồ sơ hộ. Bạn có thể thêm các thành viên khác."
			: "Hồ sơ này chưa có công dân Chủ hộ. Hãy thêm công dân vào hộ và chọn quan hệ Chủ hộ.", "blue");
		const actions = [];
		if (frappe.model.can_create("Citizen")) {
			actions.push({label: "Thêm công dân vào hộ", kind: "primary", onClick: () => frappe.new_doc("Citizen", {
				household: frm.doc.name,
				...(Number(frm.doc.member_count) === 0 ? { full_name: frm.doc.head_name, relationship: "Head" } : {}),
			})});
		}
		if (frappe.model.can_create("Household Classification")) {
			actions.push({label: "Kiểm tra phân loại hộ", kind: "secondary", onClick: () => wardClassification.show({household: frm.doc.name})});
		}
		wardUI.mountActions(frm, actions, "Bổ sung thành viên và lịch sử phân loại cho hộ này.");
		if (!frappe.model.can_read("Household Classification")) {
			frm.toggle_display("classification_section", false);
			frm.toggle_display("classification_history", false);
			return;
		}
		frappe.call({ method: "social_welfare.api.household_history", args: { household: frm.doc.name } }).then(({ message: data }) => {
			const e = frappe.utils.escape_html;
			const labels = { "Poor Household": "Hộ nghèo", "Near-poor Household": "Hộ cận nghèo", Normal: "Không thuộc hộ nghèo/cận nghèo" };
			const current = data.current;
			const incomeUnconfirmed = !Number(frm.doc.average_income) && !Number(frm.doc.income_zero_confirmed);
			const historyRows = data.history.map(row => {
				const record = `<a href="/desk/household-classification/${encodeURIComponent(row.name)}">${e(row.period)}</a>`;
				const source = row.verification_case ? `<br><a href="/desk/verification-case/${encodeURIComponent(row.verification_case)}">${e(row.verification_case)}</a>` : "";
				const effective = row.is_legacy ? "Chưa xác định" : `${e(frappe.datetime.str_to_user(row.valid_from))} – ${e(frappe.datetime.str_to_user(row.valid_to))}`;
				return `<tr><td>${record}${row.classification_standard ? `<br><small>${e(row.classification_standard)}</small>` : ""}
					${row.is_legacy ? '<br><small class="text-warning">Cần rà soát dữ liệu cũ</small>' : ""}
					${row.is_void ? '<br><small class="text-danger">Đã hủy hiệu lực</small>' : ""}</td>
					<td>${e(labels[row.classification])}</td><td>${effective}</td>
					<td>${e(row.basis || "")}${source}${row.is_void ? `<br><small>Lý do hủy: ${e(row.void_reason)}</small>` : ""}</td></tr>`;
			}).join("");
			frm.fields_dict.classification_history.$wrapper.html(`
				${incomeUnconfirmed ? '<div class="alert alert-warning">Cần xác nhận thu nhập. Hãy nhập lại thu nhập hoặc xác nhận hộ không có thu nhập trước khi gửi xác minh phân loại.</div>' : ""}
				<div class="alert ${current ? 'alert-info' : 'alert-warning'}">${current ? `Phân loại hiện tại: <strong>${e(labels[current.classification])}</strong> · ${e(current.period)}` : 'Chưa có phân loại còn hiệu lực hôm nay. Dữ liệu cũ chưa rõ kỳ không được dùng làm căn cứ hiện tại.'}</div>
				${historyRows ? `<div class="table-responsive ward-results"><table class="table ward-results-table">
					<thead><tr><th scope="col">Kỳ</th><th scope="col">Phân loại</th><th scope="col">Khoảng hiệu lực</th><th scope="col">Căn cứ</th></tr></thead><tbody>${historyRows}</tbody></table></div>`
					: '<p class="text-muted">Chưa có lịch sử phân loại. Dùng Kiểm tra phân loại hộ để bắt đầu.</p>'}`);
		});
	},
});
