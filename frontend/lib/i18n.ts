export const labels = {
  en: {
    language: 'Language', viewSample: 'View sample contract',
    unavailable: 'Live analysis is unavailable. You can still try a sample.',
    title: 'Check your loan', photo: 'Photo of your loan contract',
    analyze: 'Check contract', sample: 'Try a sample',
    total: 'Total repayment', rate: 'Effective annual rate',
    options: 'Options to explore', loading: 'Loading…',
    error: 'Could not load the result. Please try again.',
    sampleLoaded: 'Showing a fictional sample result.',
    red: 'High risk', amber: 'Review carefully', green: 'Lower risk',
  },
  th: {
    language: 'ภาษา', viewSample: 'ดูสัญญาตัวอย่าง',
    unavailable: 'ยังไม่สามารถตรวจสอบสัญญาได้ คุณยังสามารถลองดูตัวอย่างได้',
    title: 'ตรวจสอบเงินกู้', photo: 'รูปถ่ายสัญญาเงินกู้',
    analyze: 'ตรวจสอบสัญญา', sample: 'ลองดูตัวอย่าง',
    total: 'ยอดชำระคืนทั้งหมด', rate: 'อัตราดอกเบี้ยที่แท้จริงต่อปี',
    options: 'ทางเลือกที่ควรพิจารณา', loading: 'กำลังโหลด…',
    error: 'โหลดผลลัพธ์ไม่สำเร็จ กรุณาลองอีกครั้ง',
    sampleLoaded: 'กำลังแสดงผลจากข้อมูลสมมติ',
    red: 'ความเสี่ยงสูง', amber: 'ควรตรวจสอบเพิ่มเติม', green: 'ความเสี่ยงต่ำกว่า',
  },
};

export type Language = keyof typeof labels;
