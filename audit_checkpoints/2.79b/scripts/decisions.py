"""Reviewed 2.79b audit decisions. Every entry here was inspected; rules only fire where their condition holds."""

LW, RV = 'LIKELY_WRONG', 'REVIEW'
ANY = '*'


def cased(old, new):
    """Case variants (lower, Sentence, Title) of a literal replacement."""
    title = lambda s: ' '.join(w[:1].upper() + w[1:] for w in s.split(' '))
    sent = lambda s: s[:1].upper() + s[1:]
    return [(old, new), (sent(old), sent(new)), (title(old), title(new))]


# Single-entry decisions keyed by (msgid, msgctxt); msgctxt None = no context.
SINGLE = [
    dict(msgid="Path '%s' not found", ctx=None, set="Không tìm thấy đường dẫn '%s'",
         status=LW, cats=['meaning', 'grammar'],
         why="'Không được tìm' means 'not allowed to search'; the message reports the path was not found."),
    dict(msgid='Undo Push', ctx='Operator', set='Thêm Trạng Thái Hoàn Tác', status=LW, cats=['meaning'],
         why="2.79b ED_OT_undo_push (undo.c:358): 'Add an undo state (internal use only)'. 'Hoàn Tác Đẩy' reads as "
             "'undo the push'. Suggestion matches the existing description 'Thêm trạng thái hoàn tác'."),
    dict(msgid='Ping Pong', ctx=None, set='Qua Lại', status=LW, cats=['meaning', 'terminology'],
         why="2.79b rna_actuator.c:584 ActionActuator play mode: the action plays forward then back, alternating. "
             "'Nhảy' adds a jumping sense absent from the feature; owner-approved term 'Qua Lại'. "
             "Sibling 'Flipper' is 'Lật Qua Lại', so the two stay distinct."),
    dict(msgid='Pitch factor for Doppler effect calculation', ctx=None,
         set='Hệ số cao độ để tính toán hiệu ứng Doppler', status=LW, cats=['meaning'],
         why="Scene.audio_doppler_factor: audio pitch. 'độ cao' means height; audio pitch is 'cao độ' "
             "(as in SoundSequence.pitch 'Cao Độ')."),
    dict(msgid='No AnimData to set action on', ctx=None,
         set='Không có AnimData [Dữ Liệu Hoạt Họa] nào để đặt hành động vào đó cả', status=LW,
         cats=['terminology', 'english_retained'],
         why="'DữLiệuHoạtHình' fuses a translated API struct name into one token and uses 'hoạt hình' instead of "
             "the project term 'hoạt họa'. Keep the API name AnimData and explain it in brackets."),
    dict(msgid='Reset Single to Default Value', ctx='Operator',
         set='Hoàn Lại Riêng Phần Tử Này về Giá Trị Mặc Định', status=LW, cats=['grammar', 'terminology'],
         why="'Hoàn Đơn Cái' is not Vietnamese. The item resets one array element (vs 'Reset All to Default "
             "Values' = 'Hoàn Lại Toàn Bộ về các Giá Trị Mặc Định')."),
    dict(msgid='Reset Feather Animation', ctx='Operator', set='Hoàn Lại Hoạt Họa của Mép Nhòe', status=LW,
         cats=['terminology'], why="Reset → 'hoàn lại' (project term; cf. 'Reset to Default Value')."),
    dict(msgid='Cache Modifier', ctx=None, set='Bộ Điều Chỉnh Bộ Nhớ Đệm', status=LW, cats=['terminology'],
         why="MeshSequenceCacheModifier is a modifier: Modifier → 'bộ điều chỉnh', not 'bộ chỉnh sửa'."),
    dict(msgid='Nearest Vertex', ctx=None, set='Điểm Đỉnh Gần Nhất', status=LW, cats=['terminology'],
         why="Vertex → 'điểm đỉnh' (project term)."),
    dict(msgid='NGon Face-Vertex', ctx=None, set='Điểm Đỉnh-Mặt Đa Giác', status=RV, cats=['terminology'],
         why="customdata.c:1266 face-corner (vertex) layer of n-gons; Vertex → 'điểm đỉnh'."),
    dict(msgid='Copy Physics Properties', ctx='Operator', set='Sao Chép Tính Chất Vật Lý', status=LW,
         cats=['terminology'], why="Properties → 'tính chất' (project term); 'đặc tính' is used nowhere else for it."),
    dict(msgid='Copy Properties...', ctx='Operator', set='Sao Chép Tính Chất...', status=LW, cats=['terminology'],
         why="Properties → 'tính chất' (project term)."),
    dict(msgid='Cache file path', ctx=None, set='Đường dẫn đến tập tin bộ nhớ đệm', status=LW,
         cats=['omission', 'terminology'], why="PointCache.filepath is a file path; 'tập tin' (file) was omitted."),
    dict(msgid='Create specular highlights', ctx=None, set='Tạo các điểm nhấn phản xạ chuẩn', status=LW,
         cats=['terminology'], why="Specular → 'phản xạ chuẩn' (project term); the only remaining 'long lanh' use."),
    dict(msgid='Subpath used for this slot', ctx=None, set='Đường dẫn phụ cho khe này', status=LW,
         cats=['terminology', 'inconsistency'],
         why="NodeOutputFileSlotFile: Slot → 'khe' (project term; sibling 'Output File Slot' = 'Khe Ngõ Xuất...')."),
    dict(msgid='Draw overlay of texture paint uv layer', ctx=None,
         set='Vẽ lớp lồng của tầng UV sơn chất liệu', status=RV, cats=['meaning'],
         why="SpaceUVEditor.show_texpaint draws an overlay; 'bề mặt' (surface/face) is misleading."),
    dict(msgid='Hysteresis Override', ctx=None, set='Vượt Quyền Tính Trễ', status=RV, cats=['meaning', 'terminology'],
         why="'Phủ Quyết' means veto; the option overrides the scene LoD hysteresis setting. Override → 'vượt quyền'."),
    dict(msgid='Override LoD Hysteresis scene setting for this LoD level', ctx=None,
         set='Vượt quyền sắp đặt về Tính Trễ trong Mức Độ Chi Tiết của cảnh đối với Mức Độ Chi Tiết này',
         status=RV, cats=['meaning', 'terminology'], why="'Phủ quyết' (veto) → 'Vượt quyền' (override)."),
    dict(msgid='Auto Keyframe Insert Keying Set', ctx=None, set='Tự Động Chèn Khung Khóa vào Bộ Khóa', status=RV,
         cats=['meaning', 'terminology'],
         why="ToolSettings.use_keyframe_insert_keyingset: auto-keying inserts into the active keying set. Current "
             "'Bộ Khóa Tự Động Chèn Thêm' omits Keyframe → 'khung khóa'."),
    dict(msgid='Bezier', ctx=None, set='Đường Cong Bezier', status=RV, cats=['untranslated'],
         why="Keyframe interpolation enum; siblings 'Tuyến Tính', 'Bất Biến' are translated and 'Bezier Curve' is "
             "'Đường Cong Bezier'."),
    dict(msgid='Bezier', ctx='Operator', set='Đường Cong Bezier', status=RV, cats=['untranslated'],
         why="space_view3d_toolbar.py:145 'Create curve' button; untranslated while 'Bezier Curve' = 'Đường Cong Bezier'."),
    dict(msgid='The quick', ctx=None, set='Chú cáo nâu', status=RV, cats=['untranslated'],
         why="thumbs_font.c:44 N_() sample text shown in font thumbnails; translating it previews Vietnamese "
             "diacritics. The four lines render in sequence as one sample sentence."),
    dict(msgid='brown fox', ctx=None, set='nhanh nhẹn', status=RV, cats=['untranslated'],
         why="thumbs_font.c:45 font thumbnail sample line 2 of 'Chú cáo nâu / nhanh nhẹn / nhảy qua / chú chó lười'."),
    dict(msgid='jumps over', ctx=None, set='nhảy qua', status=RV, cats=['untranslated'],
         why="thumbs_font.c:46 font thumbnail sample line 3."),
    dict(msgid='the lazy dog', ctx=None, set='chú chó lười', status=RV, cats=['untranslated'],
         why="thumbs_font.c:47 font thumbnail sample line 4."),
    dict(msgid='Grease Pencil Brushes', ctx=None, set='Các Đầu Bút của Bút Chì Dầu', status=LW,
         cats=['terminology'], why="Brush → 'đầu bút' (project term)."),
    dict(msgid='Collection of grease pencil brushes', ctx=None, set='Tập hợp các đầu bút của bút chì dầu',
         status=LW, cats=['terminology'], why="Brush → 'đầu bút' (project term)."),
    dict(msgid='Drawing Brushes', ctx=None, set='Các Đầu Bút Vẽ', status=LW, cats=['terminology'],
         why="Brush → 'đầu bút' (project term)."),
    dict(msgid='Spot Blend', ctx='Operator', set='Pha Trộn Pha Đèn', status=LW, cats=['terminology', 'inconsistency'],
         why="space_view3d.py:1497 edits SpotLamp.spot_blend, whose label is 'Pha Trộn Pha Đèn'; Blend → 'pha trộn'."),
    dict(msgid='Use a preview proxy and/or timecode index for this clip', ctx=None,
         set='Sử dụng một bản đại diện xem trước và/hoặc chỉ số mã thời gian cho đoạn phim này', status=LW,
         cats=['terminology', 'grammar'],
         why="Preview → 'xem trước'; 'preview proxy' is a proxy copy used for preview ('bản đại diện xem trước')."),
    dict(msgid="Use Blender's armature vertex deformation", ctx=None,
         set='Sử dụng phương pháp biến dạng điểm đỉnh bằng khung rối của Blender', status=LW, cats=['terminology'],
         why="Armature.deform_method 'BLENDER': Armature → 'khung rối'; 'điểm đỉnh cốt' was also ungrammatical."),
    dict(msgid='Correlated Multi-Jitter', ctx=None, set='Correlated Multi-Jitter [Đa Rung Nhẹ Tương Quan]',
         status=LW, cats=['terminology', 'technical_name'],
         why="Name of the Cycles CMJ sampling algorithm: keep the English name, explain it with Jitter → 'rung nhẹ'."),
]

BRUSH_SUBS = [(r'\bbút (?:vẽ|lông)\b', 'đầu bút'), (r'\bBút (?:Vẽ|Lông)\b', 'Đầu Bút'),
              (r'(?<![Đđ]ầu )\bbút\b(?! [Cc]hì)', 'đầu bút'), (r'(?<![Đđ]ầu )\bBút\b(?! [Cc]hì)', 'Đầu Bút')]

# Pattern rules: fire when msgid matches `en` (case-insensitive), msgstr matches `need`, and not `unless`.
RULES = [
    dict(name='typo_chuong_ngai', en=r'.', need=r'[Tt]rướng ngại', subs=[('trướng ngại', 'chướng ngại'),
         ('Trướng ngại', 'Chướng ngại')], status=LW, cats=['spelling'],
         why="Spelling: 'trướng ngại vật' → 'chướng ngại vật' (obstacle); corrected 2.79b PO agrees."),
    dict(name='armature', en=r'\barmatures?\b', need=r'\b[Cc]ốt\b', unless=r'khung rối',
         subs=[(r'\bcốt\b', 'khung rối'), (r'\bCốt\b', 'Khung Rối')], regex=True, status=LW,
         cats=['terminology'], why="Armature → 'Khung Rối' (project term); 'cốt' is the superseded rendering."),
    dict(name='brush', en=r'\bbrush(?:es)?\b', need=r'\b[Bb]út\b', unless=r'đầu bút',
         subs=BRUSH_SUBS, regex=True, status=LW, cats=['terminology'],
         why="Brush → 'đầu bút' (project term); 'bút vẽ/bút lông/bút sơn' are inconsistent with the rest of the file."),
    dict(name='jitter', en=r'\bjitter', need=r'[Bb]iến [Đđ]ộng',
         subs=cased('biến động', 'rung nhẹ'), status=LW, cats=['terminology'],
         why="Jitter → 'rung nhẹ' (project term); 'biến động' means fluctuation/volatility."),
    dict(name='separate', en=r'\bseparate\b', need=r'[Tt]ách [Pp]hân|[Pp]hân [Tt]ách|[Tt]ách rời|[Pp]hân rã|tách rẽ|phân rẽ',
         subs=[('Tách Phân', 'Tách Riêng'), ('Tách phân', 'Tách riêng'), ('tách phân', 'tách riêng'),
               ('Phân Tách', 'Tách Riêng'), ('Tách rời', 'Tách riêng'), ('Phân rã', 'Tách riêng'),
               ('tách rẽ', 'tách riêng'), ('phân rẽ', 'tách riêng')], status=LW, cats=['terminology'],
         why="Separate (verb) → 'tách riêng' (project term). 'tách rẽ'/'phân rẽ' are not standard Vietnamese."),
    dict(name='assign', en=r'\bassign\b', need=r'[Cc]hỉ [Đđ]ịnh', subs=cased('chỉ định', 'ấn định'), status=LW,
         cats=['terminology'], why="Assign → 'ấn định' (project term)."),
    dict(name='hue', en=r'\bhue\b', need=r'[Ss]ắc [MmTt]', unless=r'[Ss]ắc [Tt]hái',
         subs=cased('sắc màu', 'sắc thái') + cased('sắc thể', 'sắc thái'), status=LW, cats=['terminology'],
         why="Hue → 'Sắc Thái' (project term)."),
    dict(name='object', en=r'\bobjects?\b', need=r'[Vv]ật [Tt]hể', unless=r'[Đđ]ối [Tt]ượng',
         subs=cased('vật thể', 'đối tượng'), status=LW, cats=['terminology', 'inconsistency'],
         why="Object → 'Đối Tượng': INTERFACE_VI 'Object'/'Objects' and the 20260917 PO (1,797 vs 17 uses) are "
             "canonical; this file mixes both (668 vs 555). Concept unchanged in 2.79b."),
    dict(name='snap', en=r'\bsnap', need=r'\b[Bb]ám\b', unless=r'\b[Bb]ắt\b',
         subs=[(r'\bbám\b', 'bắt'), (r'\bBám\b', 'Bắt')], regex=True, status=LW, cats=['terminology', 'inconsistency'],
         why="Snap → 'bắt dính': 20260917 PO 203 vs 8; this file mixes both."),
    dict(name='preview', en=r'\bpreview', need=r'[Dd]uyệt [Tt]hảo', subs=cased('duyệt thảo', 'xem trước'),
         status=LW, cats=['terminology', 'inconsistency'],
         why="Preview → 'xem trước': 20260917 PO 220 vs 2; this file mixes both."),
    dict(name='align', en=r'\balign', need=r'[Cc]anh [Hh]àng', subs=cased('canh hàng', 'căn chỉnh'), status=LW,
         cats=['terminology', 'inconsistency'], why="Align → 'căn chỉnh': 20260917 PO 175 vs 4; this file mixes both."),
    dict(name='dissolve', en=r'\bdissolv', need=r'[Tt]iêu [Hh]ủy', subs=cased('tiêu hủy', 'hòa tan'), status=LW,
         cats=['terminology', 'inconsistency'], why="Dissolve → 'hòa tan': 20260917 PO 35 vs 2; 'tiêu hủy' means destroy."),
    dict(name='merge', en=r'\bmerg', need=r'[Hh]ội [Nn]hập', subs=cased('hội nhập', 'hợp nhất'), status=LW,
         cats=['terminology', 'inconsistency'],
         why="Merge → 'hợp nhất': 20260917 PO 132 vs 22; 'hội nhập' means integrate/join a community."),
    dict(name='blend', en=r'\bblend', need=r'[Hh]òa [Tt]rộn', unless=r'[Pp]ha [Tt]rộn',
         subs=cased('hòa trộn', 'pha trộn'), status=LW, cats=['terminology', 'inconsistency'],
         why="Blend → 'pha trộn': 20260917 PO 153 vs 13; this file mixes both."),
    dict(name='freestyle', en=r'freestyle', need=r'PCTD',
         subs=[('Phong Cách Tự Do (PCTD)', 'Freestyle [Phong Cách Tự Do]'), ('PCTD', 'Freestyle')],
         status=LW, cats=['technical_name', 'inconsistency'],
         why="'PCTD' is an unexplained invented abbreviation. Freestyle is the renderer's name (20260917 PO uses "
             "'Freestyle' everywhere); keep the name and explain it once as 'Freestyle [Phong Cách Tự Do]'."),
]

# Function words the project writes lowercase inside Title Case labels (from lowercase_terms_vi).
CAP_LOWER = {'Các', 'Đang', 'Đã', 'Được', 'Bị', 'Chưa', 'Những', 'Của', 'Và', 'Hoặc'}
# Lowercase list words that often start a lowercase compound ('đối mặt', 'làm mịn'); the next lowercase word is left alone.
COMPOUND_HEADS = {'đối', 'làm', 'thành'}
# Two-word compounds whose second syllable is a lowercase-list word but must be capitalized in labels.
LABEL_COMPOUNDS = [('Hiện tại', 'Hiện Tại'), ('Tất cả', 'Tất Cả')]
# Lowercase words acceptable inside labels even though absent from lowercase_terms_vi.
CAP_KEEP_LOWER = {'khi', 'thôi', 'rồi', 'nhé', 'sau', 'trước', 'lại', 'nữa'}
