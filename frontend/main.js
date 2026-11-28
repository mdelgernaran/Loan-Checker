const button = document.querySelector("#sample");
const status = document.querySelector("#status");
const result = document.querySelector("#result");
const baht = new Intl.NumberFormat("th-TH");

function renderSample(data) {
  const { terms, cost, verdict, flags, lender_check, safer_options } = data;
  document.querySelector("#total").textContent = baht.format(cost.total_repaid_thb) + " บาท";
  document.querySelector("#terms").textContent = [
    "เงินต้น " + baht.format(terms.principal_thb),
    "ดอกเบี้ย " + baht.format(terms.interest_thb),
    "ค่าธรรมเนียม " + baht.format(terms.fees_thb) + " บาท",
  ].join(" · ");
  document.querySelector("#verdict").textContent = verdict;
  document.querySelector("#lender").textContent =
    lender_check.matched_name || "ยังยืนยันใบอนุญาตไม่ได้";
  document.querySelector("#flags").replaceChildren(...flags.map((flag) => {
    const item = document.createElement("li");
    item.textContent = flag;
    return item;
  }));
  document.querySelector("#options").replaceChildren(...safer_options.map((option) => {
    const card = document.createElement("article");
    const title = document.createElement("h3");
    const description = document.createElement("p");
    const link = document.createElement("a");
    title.textContent = option.title;
    description.textContent = option.description;
    link.href = option.source_url;
    link.textContent = "ดูข้อมูลจากหน่วยงานกำกับ";
    card.append(title, description, link);
    return card;
  }));
  result.hidden = false;
}

button.addEventListener("click", async () => {
  button.disabled = true;
  status.textContent = "กำลังโหลดตัวอย่าง…";
  try {
    const response = await fetch("/api/sample");
    if (!response.ok) throw new Error("Sample request failed");
    renderSample(await response.json());
    status.textContent = "แสดงผลตัวอย่างแล้ว";
  } catch {
    status.textContent = "โหลดตัวอย่างไม่สำเร็จ กรุณาลองอีกครั้ง";
  } finally {
    button.disabled = false;
  }
});
