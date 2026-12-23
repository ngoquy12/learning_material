import React from 'react';
import {interpolate} from 'remotion';
import {C, HEAD} from '../lib/theme';
import {useScene} from '../lib/timeline';
import {Appear, Big, Card, Chip, Kicker, Row, Small, Swap, ease} from '../lib/ui';
import {CodeView} from '../lib/code';
import {ArrayTrace, CompareBars, GrowthChart, VarPanel, traceState} from '../lib/dsa';
import {META} from './script';

const FIND = `def find_student(students, target_code):
    for student in students:
        if student["code"] == target_code:
            return student["name"]
    return None`;

const BAD = `def find_student_bad(students, target_code):
    i = 0
    while students[i]["code"] != target_code:
        i += 1
    return students[i]["name"]`;

const THREE = ['RL1001', 'RL1002', 'RL1003'];

/* 1. Mở đầu */
export const S01: React.FC = () => {
  const {at} = useScene();
  return (
    <div>
      <Appear at={0}><Chip>{META.course.split(' ')[0]} · {META.lesson}</Chip></Appear>
      <Appear at={6}><div style={{fontFamily: HEAD, fontSize: 84, fontWeight: 800, lineHeight: 1.15, marginTop: 28, color: C.ink, maxWidth: 1350}}>{META.title}</div></Appear>
      <Appear at={12}><div style={{fontSize: 40, color: C.muted, marginTop: 20}}>{META.course.split(' ').slice(1).join(' ')}</div></Appear>
      <Row style={{marginTop: 64}} gap={24}>
        <Appear at={at('làm quen với môn')}><Chip color={C.ink} bg="#e2e8f0">1. Định hướng môn học</Chip></Appear>
        <Appear at={at('thuật toán là gì')}><Chip color={C.sky} bg={C.skySoft}>2. Thuật toán là gì</Chip></Appear>
        <Appear at={at('tốt hay chưa tốt')}><Chip color={C.green} bg={C.greenSoft}>3. Đánh giá thuật toán</Chip></Appear>
      </Row>
    </div>
  );
};

/* 2. Bốn chặng */
export const S02: React.FC = () => {
  const {at, frame} = useScene();
  const stages = [
    {cue: 'Đầu tiên', t: 'Đo hiệu quả', d: 'Nhanh hay chậm, đệ quy'},
    {cue: 'Tiếp theo', t: 'Cấu trúc dữ liệu tuyến tính', d: 'Danh sách liên kết, ngăn xếp, hàng đợi'},
    {cue: 'Chặng thứ ba', t: 'Tra cứu, sắp xếp, tìm kiếm', d: 'Việc phần mềm nào cũng làm'},
    {cue: 'chặng cuối', t: 'Tối ưu và kiểm chứng', d: 'Kiểm thử, đọc mã do AI viết'},
  ];
  const starts = stages.map((s) => at(s.cue));
  const active = starts.filter((s) => frame >= s).length - 1;
  return (
    <Row gap={28}>
      {stages.map((s, i) => (
        <Appear key={s.t} at={starts[i]} style={{flex: 1}}>
          <Card active={i === active} style={{height: 400}}>
            <div style={{width: 64, height: 64, borderRadius: 999, background: i <= active ? C.red : C.line, color: '#fff', fontFamily: HEAD, fontSize: 32, fontWeight: 800, display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 22}}>{i + 1}</div>
            <Big size={42}>{s.t}</Big>
            <Small>{s.d}</Small>
          </Card>
        </Appear>
      ))}
    </Row>
  );
};

/* 3. Học xong làm được gì */
export const S03: React.FC = () => {
  const {at} = useScene();
  const items = [
    {cue: 'ước lượng được', t: 'Ước lượng tốc độ', d: 'Mã chạy nhanh hay chậm khi dữ liệu lớn lên'},
    {cue: 'tự cài đặt được', t: 'Tự cài đặt', d: 'Cấu trúc dữ liệu, không chỉ gọi hàm có sẵn'},
    {cue: 'chỉ ra chỗ sai', t: 'Phản biện mã AI', d: 'Chỉ ra chỗ sai rồi sửa lại'},
  ];
  return (
    <div style={{display: 'flex', flexDirection: 'column', gap: 32}}>
      <Row gap={28}>
        {items.map((s, i) => (
          <Appear key={s.t} at={at(s.cue)} style={{flex: 1}}>
            <Card style={{height: 270}}>
              <Kicker>Làm được {i + 1}</Kicker>
              <Big size={42}>{s.t}</Big>
              <Small>{s.d}</Small>
            </Card>
          </Appear>
        ))}
      </Row>
      <Row gap={28}>
        <Appear at={at('Cuối môn')} style={{flex: 2}}>
          <Card active accent={C.green} style={{height: '100%'}}>
            <Kicker color={C.green}>Sản phẩm cuối môn</Kicker>
            <Big size={38}>Ứng dụng Python dùng thư viện cấu trúc dữ liệu tự viết</Big>
          </Card>
        </Appear>
        <Appear at={at('phỏng vấn')} style={{flex: 1}}>
          <Card active accent={C.sky} style={{height: '100%'}}>
            <Kicker color={C.sky}>Đi làm</Kicker>
            <Big size={38}>Chủ đề quen thuộc khi phỏng vấn</Big>
          </Card>
        </Appear>
      </Row>
    </div>
  );
};

/* 4. Bài toán thực tế */
export const S04: React.FC = () => {
  const {at, frame, fps} = useScene();
  const a = at('Năm đầu');
  const b = at('Hai năm sau');
  const q = at('tại sao');
  const count = Math.round(interpolate(frame, [b, b + fps * 1.5], [200, 500000], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  const dots = '.'.repeat(1 + (Math.floor(frame / 10) % 3));
  return (
    <Row gap={40} style={{alignItems: 'center'}}>
      <Appear at={a} style={{flex: 1}}>
        <Card style={{height: 420}}>
          <Kicker color={C.green}>Năm đầu</Kicker>
          <Big size={110}>200</Big>
          <Small size={34}>học viên</Small>
          <div style={{marginTop: 30}}><Chip color={C.green} bg={C.greenSoft}>Kết quả hiện ngay</Chip></div>
        </Card>
      </Appear>
      <Appear at={b} style={{flex: 1}}>
        <Card active style={{height: 420}}>
          <Kicker>Hai năm sau</Kicker>
          <Big size={110} color={C.red}>{count.toLocaleString('vi-VN')}</Big>
          <Small size={34}>học viên</Small>
          <div style={{marginTop: 30}}><Chip>Đang tra cứu{dots}</Chip></div>
        </Card>
      </Appear>
      <Appear at={q} style={{width: 360, textAlign: 'center'}}>
        <div style={{fontFamily: HEAD, fontSize: 240, fontWeight: 800, color: C.red, lineHeight: 1}}>?</div>
        <div style={{fontSize: 32, color: C.text, fontWeight: 600}}>Mã nguồn không đổi một dòng</div>
      </Appear>
    </Row>
  );
};

/* 5. Thuật toán là gì: đầu vào, đầu ra, các bước, rồi thành mã */
export const S05: React.FC = () => {
  const {at, frame} = useScene();
  const code = at('Viết bằng Python');
  const steps = [
    {cue: 'xét lần lượt', t: 'Xét lần lượt từng học viên', line: [1]},
    {cue: 'gặp mã trùng', t: 'Mã trùng thì trả về tên', line: [2, 3]},
    {cue: 'xét hết mà', t: 'Xét hết không thấy thì trả về None', line: [4]},
  ];
  const kHl = Math.floor(((frame - code) / (at('Cách xét') - code + 1)) * 3);
  const hl = frame >= code && kHl >= 0 && kHl < 3 ? steps[kHl].line : [];
  const a = (
    <div style={{width: '100%'}}>
      <Row gap={32} style={{alignItems: 'center'}}>
        <Appear at={at('đầu vào là')} style={{flex: 1}}>
          <Card active accent={C.sky}><Kicker color={C.sky}>Đầu vào</Kicker><Big size={38}>Danh sách học viên, mã cần tìm</Big></Card>
        </Appear>
        <Appear at={at('đầu vào là')} style={{fontSize: 72, color: C.muted}}>→</Appear>
        <Appear at={at('còn đầu ra')} style={{flex: 1}}>
          <Card active accent={C.green}><Kicker color={C.green}>Đầu ra</Kicker><Big size={38}>Tên học viên, hoặc None</Big></Card>
        </Appear>
      </Row>
      <Appear at={at('Các bước thì')} style={{marginTop: 32}}>
        <Card>
          <Kicker>Các bước</Kicker>
          {steps.map((s, i) => (
            <Appear key={s.t} at={at(s.cue)}>
              <div style={{display: 'flex', alignItems: 'center', gap: 20, marginTop: 10}}>
                <div style={{width: 48, height: 48, borderRadius: 999, background: C.red, color: '#fff', fontWeight: 800, fontSize: 26, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{i + 1}</div>
                <div style={{fontSize: 34, fontWeight: 600, color: C.ink}}>{s.t}</div>
              </div>
            </Appear>
          ))}
        </Card>
      </Appear>
    </div>
  );
  const b = (
    <Row gap={40} style={{alignItems: 'center', width: '100%'}}>
      <div style={{flex: 1.7}}><CodeView code={FIND} hl={hl} title="Ba bước viết bằng Python" /></div>
      <Appear at={at('tìm kiếm tuần tự')} style={{flex: 1}}>
        <Card active>
          <Kicker>Tên gọi</Kicker>
          <Big size={50}>Tìm kiếm tuần tự</Big>
          <Small>Xét lần lượt từ đầu đến cuối danh sách</Small>
        </Card>
      </Appear>
    </Row>
  );
  return <div style={{height: 600}}><Swap at={code} a={a} b={b} /></div>;
};

/* 6. Tính đúng và tính dừng */
export const S06: React.FC = () => {
  const {at, frame} = useScene();
  const hl = frame >= at('trả về giá trị rỗng') ? [4] : frame >= at('vòng lặp tự dừng') ? [1] : [];
  return (
    <Row gap={40} style={{alignItems: 'center'}}>
      <div style={{flex: 1, display: 'flex', flexDirection: 'column', gap: 28}}>
        <Appear at={at('tính đúng')}>
          <Card active={frame < at('tính dừng')} accent={C.green}>
            <Kicker color={C.green}>Tính đúng</Kicker>
            <Small size={34}>Đầu vào hợp lệ nào cũng cho kết quả đúng, kể cả khi mã không có.</Small>
          </Card>
        </Appear>
        <Appear at={at('tính dừng')}>
          <Card active={frame >= at('tính dừng') && frame < at('Hàm của chúng ta')} accent={C.sky}>
            <Kicker color={C.sky}>Tính dừng</Kicker>
            <Small size={34}>Phải kết thúc: không chạy mãi, không dừng giữa chừng vì lỗi.</Small>
          </Card>
        </Appear>
      </div>
      <Appear at={at('Hàm của chúng ta')} style={{flex: 1.35}}>
        <CodeView code={FIND} hl={hl} size={29} title="Hàm có đủ cả hai tính chất" />
      </Appear>
    </Row>
  );
};

/* 7. Đếm số bước: mũi tên chạy trên 3 học viên, rồi đồ thị n bước */
export const S07: React.FC = () => {
  const {at, fps} = useScene();
  const step = Math.round(fps * 0.55);
  const runs = [
    {cue: 'mã đứng đầu', label: 'Mã đứng đầu', target: 'RL1001'},
    {cue: 'mã đứng cuối', label: 'Mã đứng cuối', target: 'RL1003'},
    {cue: 'Còn mã không có', label: 'Mã không có', target: 'RL2000'},
  ];
  const chart = at('Gọi n là');
  const a = (
    <div style={{width: '100%'}}>
      <Appear at={at('đếm số bước')}>
        <Chip>Không đo số giây, mà đếm số bước: số lần so sánh mã</Chip>
      </Appear>
      <div style={{marginTop: 36, display: 'flex', flexDirection: 'column', gap: 22}}>
        {runs.map((r) => (
          <Appear key={r.label} at={at(r.cue)}>
            <ArrayTrace cells={THREE} target={r.target} start={at(r.cue) + 10} stepFrames={step} label={r.label} cellW={190} compact />
          </Appear>
        ))}
      </div>
    </div>
  );
  const b = (
    <Row gap={48} style={{alignItems: 'center', width: '100%'}}>
      <GrowthChart start={chart} maxN={500000} width={1000} height={540} points={[
        {n: 200, at: at('Hai trăm học viên'), color: C.green},
        {n: 500000, at: at('còn năm trăm nghìn')},
      ]} />
      <div style={{flex: 1, display: 'flex', flexDirection: 'column', gap: 24}}>
        <Card active>
          <Big size={44}>Tìm kiếm tuần tự cần nhiều nhất <span style={{color: C.red}}>n</span> bước</Big>
          <Small>Mã đứng cuối hoặc không có: phải xét hết danh sách.</Small>
        </Card>
        <Appear at={at('Hai trăm học viên')}><Chip color={C.green} bg={C.greenSoft}>n = 200: nhiều nhất 200 bước</Chip></Appear>
        <Appear at={at('còn năm trăm nghìn')}><Chip>n = 500.000: nhiều nhất 500.000 bước</Chip></Appear>
      </div>
    </Row>
  );
  return <div style={{height: 600}}><Swap at={chart} a={a} b={b} /></div>;
};

/* 8. Ba ví dụ trong bài đọc */
export const S08: React.FC = () => {
  const {at} = useScene();
  const ex = [
    {cue: 'mô tả thuật toán', t: 'Mô tả thuật toán', d: 'Kiểm tra học phí: đầu vào, đầu ra, các bước', c: C.sky},
    {cue: 'chạy thử hàm', t: 'Kiểm tra đúng và dừng', d: 'Mã có, mã không có, danh sách rỗng', c: C.green},
    {cue: 'ví dụ khá bất ngờ', t: 'So sánh bằng số bước', d: 'Hai cách cùng đúng, khác số bước', c: C.red},
  ];
  return (
    <div style={{display: 'flex', flexDirection: 'column', gap: 30}}>
      <Row gap={28}>
        {ex.map((e, i) => (
          <Appear key={e.t} at={at(e.cue)} style={{flex: 1}}>
            <Card active accent={e.c} style={{height: 250}}>
              <Kicker color={e.c}>Ví dụ {i + 1}</Kicker>
              <Big size={38}>{e.t}</Big>
              <Small>{e.d}</Small>
            </Card>
          </Appear>
        ))}
      </Row>
      <CompareBars max={1000} items={[
        {label: 'Xét hết danh sách', value: 1000, text: '1.000 bước', at: at('một nghìn bước')},
        {label: 'Dừng sớm', value: 51, text: '51 bước', at: at('năm mươi mốt'), color: C.green},
      ]} />
    </div>
  );
};

/* 9. Lỗi vòng while: i chạy quá cuối danh sách */
export const S09: React.FC = () => {
  const {at, frame, fps} = useScene();
  const t0 = at('Mình theo dõi');
  const step = Math.round(fps * 0.85);
  const st = traceState(THREE, 'RL2000', frame, t0, step, true);
  const hl = frame >= t0 && !st.done ? [2, 3] : frame >= t0 && st.done ? [2] : frame >= at('vòng lặp chỉ dừng') && frame < t0 ? [2] : [];
  const fix = at('Cách sửa');
  return (
    <div style={{display: 'flex', flexDirection: 'column', gap: 26}}>
      <Row gap={32} style={{alignItems: 'flex-start'}}>
        <div style={{flex: 1.4}}><CodeView code={BAD} bad hl={hl} size={28} title="Cách sai cần tránh: chỉ dừng khi gặp mã cần tìm" /></div>
        <Appear at={t0} style={{flex: 0.6}}>
          <VarPanel title="Theo dõi biến" vars={[
            ['target_code', '"RL2000"'],
            ['i', st.pos < 0 ? '0' : String(st.pos)],
            ['len(students)', '3'],
          ]} />
        </Appear>
      </Row>
      <Appear at={at('một mã không hề có')}>
        <ArrayTrace cells={THREE} target="RL2000" start={t0} stepFrames={step} overflow cellW={200} />
      </Appear>
      <Appear at={fix}>
        <Chip color={C.green} bg={C.greenSoft} size={30}>Sửa: dùng vòng for và return None. Luôn thử thêm mã không có và danh sách rỗng.</Chip>
      </Appear>
    </div>
  );
};

/* 10. Kết luận sau một lần chạy nhỏ */
export const S10: React.FC = () => {
  const {at} = useScene();
  return (
    <div style={{display: 'flex', flexDirection: 'column', gap: 36}}>
      <CompareBars max={500000} items={[
        {label: 'Dữ liệu thử: 5', value: 5, text: '5 bước', at: at('năm học viên, thấy'), color: C.green},
        {label: 'Dữ liệu thật: 500.000', value: 500000, text: '500.000 bước', at: at('dữ liệu thật')},
      ]} />
      <Appear at={at('đếm số bước theo n')}>
        <Card active accent={C.sky}>
          <Kicker color={C.sky}>Cách tránh</Kicker>
          <Big size={40}>Đếm số bước theo n, rồi thay n bằng kích thước dữ liệu thật</Big>
        </Card>
      </Appear>
    </div>
  );
};

/* 11. Kết luận */
export const S11: React.FC = () => {
  const {at, frame} = useScene();
  const pts = [
    {cue: 'Một,', t: 'Thuật toán: dãy bước biến đầu vào thành đầu ra'},
    {cue: 'Hai,', t: 'Dùng được khi đúng và dừng'},
    {cue: 'Ba,', t: 'So sánh bằng số bước theo n'},
  ];
  const cta = at('mở bài đọc');
  const pulse = 1 + 0.03 * Math.sin(Math.max(0, frame - cta) / 6) * ease(frame, cta);
  return (
    <div>
      <Appear at={0}><div style={{fontFamily: HEAD, fontSize: 64, fontWeight: 800, color: C.ink, marginBottom: 40}}>Ba ý cần nhớ</div></Appear>
      <Row gap={48} style={{alignItems: 'center'}}>
        <div style={{flex: 1.4, display: 'flex', flexDirection: 'column', gap: 26}}>
          {pts.map((p, i) => (
            <Appear key={p.t} at={at(p.cue)}>
              <div style={{display: 'flex', alignItems: 'center', gap: 26}}>
                <div style={{width: 80, height: 80, borderRadius: 999, background: C.red, color: '#fff', fontFamily: HEAD, fontSize: 40, fontWeight: 800, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0}}>{i + 1}</div>
                <Big size={42}>{p.t}</Big>
              </div>
            </Appear>
          ))}
        </div>
        <Appear at={cta} style={{flex: 1}}>
          <div style={{transform: `scale(${pulse})`}}>
            <Card active>
              <Kicker>Việc tiếp theo</Kicker>
              <Small size={34}>Mở bài đọc, chạy thử 3 ví dụ, bấm mô phỏng, làm phần tự kiểm tra.</Small>
            </Card>
          </div>
        </Appear>
      </Row>
    </div>
  );
};

export const SCENE_COMPONENTS: React.FC[] = [S01, S02, S03, S04, S05, S06, S07, S08, S09, S10, S11];
export const SECTION_LABELS = [
  '', 'Định hướng môn học', 'Định hướng môn học', 'Bài toán thực tế', 'Thuật toán', 'Thuật toán',
  'Đánh giá hiệu quả', 'Ví dụ trong bài đọc', 'Lỗi thường gặp 1', 'Lỗi thường gặp 2', '',
];
/** Cảnh dùng khung không tiêu đề (mở đầu, kết thúc). */
export const PLAIN = new Set([0, 10]);
