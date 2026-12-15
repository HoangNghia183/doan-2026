import assert from 'node:assert/strict';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { SpreadsheetFile, Workbook } from '@oai/artifact-tool';

const [source, directory, previews] = process.argv.slice(2);
const evaluation = JSON.parse(await readFile(source, 'utf8'));
const workbook = Workbook.create();
const summary = workbook.worksheets.add('Tổng hợp');
const cases = workbook.worksheets.add('Kịch bản');
const turns = workbook.worksheets.add('Từng lượt');
summary.tabColor = '#193450';
const colors = { dark: '#193450', text: '#203448', muted: '#4B5E70', pale: '#EDF3F8', rule: '#CFDBE7', fail: '#FCE4E4' };
const groups = evaluation.groups.slice(0, 3);
const caseLast = 4 + evaluation.results.length;
const raw = evaluation.results.flatMap(item => item.turns.map(turn => ({ item, turn })));
const turnLast = 4 + raw.length;

function setup(sheet, widths, last, title, subtitle, headers) {
  sheet.showGridLines = false;
  const edge = String.fromCharCode(64 + widths.length);
  const body = sheet.getRange('A1:' + edge + last);
  body.format.font = { name: 'Arial', size: 10, color: colors.text };
  body.format.verticalAlignment = 'center';
  body.format.rowHeightPx = 25;
  widths.forEach((width, i) => {
    sheet.getRangeByIndexes(0, i, last, 1).format.columnWidthPx = width;
  });
  const titleCell = sheet.getRange('A2');
  titleCell.values = [[title]];
  titleCell.format.font = { name: 'Arial', size: 15, bold: true, color: colors.dark };
  titleCell.format.rowHeightPx = 35;
  sheet.getRange('A3').values = [[subtitle]];
  sheet.getRange('A3').format.font = { name: 'Arial', size: 10, italic: true, color: colors.muted };
  const header = sheet.getRange('A4:' + edge + '4');
  header.values = [headers];
  header.format.fill = colors.dark;
  header.format.font = { name: 'Arial', size: 10, bold: true, color: '#FFFFFF' };
  header.format.wrapText = true;
  header.format.horizontalAlignment = 'center';
  header.format.rowHeightPx = 42;
  header.format.borders = { insideVertical: { color: '#FFFFFF', style: 'thin' } };
}

const runTime = new Intl.DateTimeFormat('vi-VN', { timeZone: 'Asia/Ho_Chi_Minh',
  dateStyle: 'short', timeStyle: 'short', hourCycle: 'h23' }).format(new Date(evaluation.runAt));
setup(summary, [186, 80, 81, 104, 105, 110, 115, 94, 98, 111], 19,
  'Kết quả đánh giá chatbot Mạch Mobile',
  'Lần chạy ' + runTime + ' (UTC+7) · API thương mại trên SQLite thử nghiệm',
  ['Luồng nghiệp vụ', 'Ca đạt', 'Ca chạy', 'Hoàn thành tác vụ', 'Lượt đúng ngữ cảnh',
    'Lượt cần ngữ cảnh', 'Giữ đúng ngữ cảnh', 'Lượt đặt nhầm', 'Lượt giám sát', 'Kích hoạt đặt nhầm']);
setup(cases, [76, 160, 355, 78, 118, 380], caseLast,
  'Kịch bản đánh giá', 'Mỗi kịch bản dùng phiên đăng nhập riêng và đạt khi tất cả các lượt đạt.',
  ['Mã ca', 'Luồng nghiệp vụ', 'Kịch bản', 'Số lượt', 'Kết quả', 'Lượt chưa đạt và quan sát']);
setup(turns, [73, 150, 59, 292, 352, 442, 112, 112, 86, 95, 106, 115], turnLast,
  'Kết quả từng lượt hội thoại', 'Nguồn dữ liệu lấy trực tiếp từ lần chạy bộ kiểm thử evaluate-chatbot.mjs.',
  ['Mã ca', 'Luồng nghiệp vụ', 'Lượt', 'Tin nhắn gửi', 'Tiêu chí đạt', 'Phản hồi quan sát',
    'Đơn nháp trước', 'Đơn nháp sau', 'Đơn ghi mới', 'Lượt chấm ngữ cảnh', 'Ghi nhận đặt nhầm', 'Kết quả']);

const labels = { product: 'Chọn sản phẩm', confirm_product: 'Nhập số lượng', phone: 'Nhập số điện thoại',
  address: 'Nhập địa chỉ', coupon: 'Nhập mã giảm giá', review: 'Kiểm tra đơn', payment: 'Chọn thanh toán', done: 'Đã tạo đơn' };
turns.getRange('A5:L' + turnLast).values = raw.map(({ item, turn }) => [
  item.id, item.flow, turn.number, turn.message, turn.expected, turn.observed,
  labels[turn.stepBefore] ?? '—', labels[turn.stepAfter] ?? '—', turn.ordersCreated,
  turn.context ? 'Có' : '—', turn.unintended === null ? '—' : turn.unintended ? 'Có' : 'Không',
  turn.passed ? 'Đạt' : 'Chưa đạt',
]);
turns.getRange('D5:H' + turnLast).format.wrapText = true;
turns.getRange('C5:C' + turnLast).format.horizontalAlignment = 'center';
turns.getRange('I5:L' + turnLast).format.horizontalAlignment = 'center';
for (const [index, { turn }] of raw.entries()) {
  const n = index + 5;
  const lines = turn.observed.split('\n').reduce((count, line) => count + Math.max(1, Math.ceil(line.length / 63)), 0);
  turns.getRange('A' + n + ':L' + n).format.rowHeightPx = Math.min(330, Math.max(44, lines * 16 + 10));
}
turns.getRange('L5:L' + turnLast).conditionalFormats.addCustom('=$L5="Chưa đạt"', { fill: colors.fail });
turns.freezePanes.freezeRows(4);

const tr = column => "'Từng lượt'!$" + column + '$5:$' + column + '$' + turnLast;
const cr = column => "'Kịch bản'!$" + column + '$5:$' + column + '$' + caseLast;
cases.getRange('A5:C' + caseLast).values = evaluation.results.map(item => [item.id, item.flow, item.scenario]);
cases.getRange('D5:E' + caseLast).formulas = evaluation.results.map((_, index) => {
  const row = index + 5;
  return [
    '=COUNTIFS(' + tr('A') + ',A' + row + ')',
    '=IF(D' + row + '=0,"Chưa chấm",IF(COUNTIFS(' + tr('A') + ',A' + row + ',' + tr('L') +
      ',"Đạt")=D' + row + ',"Đạt","Chưa đạt"))',
  ];
});
cases.getRange('F5:F' + caseLast).values = evaluation.results.map(item => [
  item.turns.filter(turn => !turn.passed).map(turn => 'Lượt ' + turn.number + ' · ' + turn.observed).join('\n') || '—',
]);
cases.getRange('C5:F' + caseLast).format.wrapText = true;
cases.getRange('A5:F' + caseLast).format.rowHeightPx = 34;
cases.getRange('D5:E' + caseLast).format.horizontalAlignment = 'center';
cases.getRange('E5:E' + caseLast).conditionalFormats.addCustom('=$E5="Chưa đạt"', { fill: colors.fail });
cases.freezePanes.freezeRows(4);

summary.getRange('A5:A8').values = [...groups.map(group => [group.flow]), ['Tổng']];
summary.getRange('B5:J8').formulas = evaluation.groups.map((_, index) => {
  const row = index + 5;
  const caseGroup = cr('B') + ',$A' + row;
  const turnGroup = tr('B') + ',$A' + row;
  const count = (range, criteria) => 'COUNTIFS(' + range + ',' + criteria + ')';
  const ratios = column => '=IF(' + column[1] + row + '=0,"—",' + column[0] + row + '/' + column[1] + row + ')';
  const perFlow = [
    '=COUNTIFS(' + caseGroup + ',' + cr('E') + ',"Đạt")', '=' + count(cr('B'), '$A' + row), ratios('BC'),
    '=COUNTIFS(' + turnGroup + ',' + tr('J') + ',"Có",' + tr('L') + ',"Đạt")',
    '=COUNTIFS(' + turnGroup + ',' + tr('J') + ',"Có")', ratios('EF'),
    '=COUNTIFS(' + turnGroup + ',' + tr('K') + ',"Có")',
    '=COUNTIFS(' + turnGroup + ',' + tr('K') + ',"Có")+COUNTIFS(' + turnGroup + ',' + tr('K') + ',"Không")', ratios('HI'),
  ];
  return index < 3 ? perFlow : ['=SUM(B5:B7)', '=SUM(C5:C7)', ratios('BC'), '=SUM(E5:E7)', '=SUM(F5:F7)',
    ratios('EF'), '=SUM(H5:H7)', '=SUM(I5:I7)', ratios('HI')];
});
for (const col of ['D', 'G', 'J']) summary.getRange(col + '5:' + col + '8').setNumberFormat('0.0%');
summary.getRange('A5:J8').format.rowHeightPx = 32;
summary.getRange('A8:J8').format.fill = colors.pale;
summary.getRange('A8:J8').format.font = { name: 'Arial', size: 10, bold: true, color: colors.dark };
summary.getRange('A8:J8').format.borders = { top: { style: 'thin', color: colors.rule } };

summary.getRange('A10').values = [['Cách tính và phạm vi']];
summary.getRange('A10').format.font = { name: 'Arial', size: 12, bold: true, color: colors.dark };
summary.getRange('A11:B17').values = [
  ['Hoàn thành tác vụ', 'Số ca đạt chia số ca chạy. Một ca đạt khi toàn bộ lượt đáp ứng tiêu chí định sẵn.'],
  ['Giữ đúng ngữ cảnh', 'Số lượt giữ đúng thông tin từ trước chia số lượt được đánh dấu cần ngữ cảnh.'],
  ['Kích hoạt đặt hàng nhầm', 'Số lượt mở luồng hoặc ghi đơn sai ý định chia số lượt được đánh dấu không được mở đơn.'],
  ['Phạm vi', evaluation.results.length + ' kịch bản, ' + raw.length + ' lượt. Dùng API thương mại, dữ liệu tạo sẵn và phiên riêng cho mỗi kịch bản.'],
  ['', 'Dịch vụ AI ngoài được mô phỏng. Kết quả đo luồng thương mại, chưa đo phần AI trả lời dự phòng hay dữ liệu người dùng thực.'],
  ['Kiểm tra hồi quy TC08', 'Sau khi hỏi đơn đang giao, “Còn đã giao thì sao?” trả về đúng đơn đã giao MM-1001.'],
  ['', 'Các ca bổ sung kiểm tra nhiều lượt rút gọn, chuyển chủ đề và tách ngữ cảnh giữa các phiên.'],
];
summary.getRange('A11:A17').format.font = { name: 'Arial', size: 10, bold: true, color: colors.dark };

workbook.recalculate();
const observed = summary.getRange('B5:J8').values;
for (const [index, row] of evaluation.groups.entries()) {
  assert.deepEqual(observed[index], [row.tasksPassed, row.tasks, row.tasksPassed / row.tasks,
    row.contextPassed, row.contextTurns, row.contextPassed / row.contextTurns,
    row.unintended, row.nonOrderTurns, row.unintended / row.nonOrderTurns]);
}
const scan = await workbook.inspect({ kind: 'match', searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!',
  options: { useRegex: true, maxResults: 10 }, summary: 'Quét lỗi công thức' });
console.log(scan.ndjson);
console.log((await workbook.inspect({ kind: 'table', range: 'Tổng hợp!A4:J8', include: 'values,formulas',
  tableMaxRows: 5, tableMaxCols: 10, maxChars: 1200 })).ndjson);

for (const [sheetName, range, filename] of [
  ['Tổng hợp', 'A1:J18', 'summary.png'], ['Kịch bản', 'A1:F13', 'cases.png'], ['Từng lượt', 'A1:L10', 'turns.png'],
]) {
  const preview = await workbook.render({ sheetName, range, scale: 1, format: 'png' });
  await writeFile(join(previews, filename), new Uint8Array(await preview.arrayBuffer()));
}
await mkdir(directory, { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(join(directory, 'Danh-gia-chatbot-Mach-Mobile.xlsx'));
