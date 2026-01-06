import guitarpro
from .constants import *
from .chord_score import score_chord
from .tonality import identify_tonality, identify_tonality_ks


def safe_identify_keys(notes_with_duration, use_ks=True):
    """
    Returns:
    - If use_ks=True: dict[root][mode] where mode is 'major' or 'minor'
    - If use_ks=False: dict[root][tonality_name] where tonality_name can be various modes
    """
    if use_ks:
        scores = identify_tonality_ks(notes_with_duration)
    else:
        scores = identify_tonality(notes_with_duration)
    if not scores:
        # no notes, return empty dict with structure based on use_ks
        if use_ks:
            scores = {root: {} for root in NOTES}
        else:
            scores = {root: {} for root in NOTES}
    return scores


class SimpleScore:
    def __init__(self, gp_data, debug=False, use_ks=True, progress_callback=None): # gp_data is a GuitarPro data structure
        self.gp_data = gp_data
        self.title = gp_data.title
        self.artist = gp_data.artist
        self.tempo = gp_data.tempo
        self.tempo_name = gp_data.tempoName
        self.debug = debug
        self.use_ks = use_ks
        self.progress_callback = progress_callback
        # extract guitar track
        self.guitar_tracks = []
        for track in self.gp_data.tracks:
            if track.channel.instrument in range(GUITAR_MIDI_INSTRUMENT[0], GUITAR_MIDI_INSTRUMENT[1] + 1):
                self.guitar_tracks.append(track)
        
        message = f"Found {len(self.guitar_tracks)} guitar tracks"
        if self.progress_callback:
            self.progress_callback(message)
        else:
            print(message)
        if len(self.guitar_tracks) == 0:
            raise ValueError("No guitar track found in the file")

    def generate_simple_score(self):
        all_content = [] # (track -> measure -> content)
        for track in self.guitar_tracks:
            track_content = []
            for measure in track.measures:
                content = self.handle_measure(measure, track.strings)
                if self.debug:
                    print(f"Track: {track.name}, Measure: {measure.number}, Content: {content}")
                track_content.append(content)
            all_content.append(track_content)
        
        # key tracking
        # all keys in each measure
        notes_per_measure = [] # flatten all tracks into a single list

        for track_content in all_content:
            for i, measure_content in enumerate(track_content): # each measure_content is a list of (pos, duration, notes, chord_name)
                if len(notes_per_measure) <= i:
                    notes_per_measure.append([])
                for content in measure_content:
                    notes_per_measure[i].extend([(note, content['duration']) for note in content['notes']])
        
        all_keys = KeyTracker(use_ks=self.use_ks).track(notes_per_measure)

        for track_content in all_content:
            for i, measure_content in enumerate(track_content):
                for content in measure_content:
                    content['relative_chord_name'] = self.chord_to_relative_chord(content['chord_name'], all_keys[i])
        return all_content, all_keys # (all_content, all_keys)

    def handle_measure(self, measure, tuning): # handle measure level data
        # handle time signature
        time_signature = measure.timeSignature # numerator, denominator, isDotted, tuplet, enters
        number_of_units = time_signature.numerator * TIME_RESOLUTION // time_signature.denominator.value # number of units in a measure, e.g. 3/4 = 3 * 24 / 4 = 18 units
        ticks_per_unit = TICK_PER_QUARTER_NOTE * time_signature.numerator * 4 // time_signature.denominator.value // number_of_units
        key_signature = measure.keySignature # (key, mode)
        voices = measure.voices # list of voices

        all_beats = []
        for voice in voices:
            for beat in voice.beats:     # flatten the beats list of each voice into a single list
                all_beats.append((beat.start, beat))
        all_beats.sort(key=lambda x: x[0])

        first_beat_start = all_beats[0][0]
        content = []  # list of (pos, duration, notes, chord_name)
        for beat_start_tick, beat in all_beats:
            relative_pos = beat_start_tick - first_beat_start
            pos = relative_pos // ticks_per_unit if ticks_per_unit > 0 else 0
            if pos >= number_of_units:
                continue
            duration = self.duration_to_units(
                beat.duration.value,
                beat.duration.isDotted
            )

            if beat.notes:
                # get notes and sort by note index
                notes = []
                for note in beat.notes:
                    string_num = note.string
                    fret_num = note.value
                    effect = note.effect
                    note_name, note_idx = self.get_note_name(string_num - 1, fret_num, tuning, effect)
                    # print(f"String {string_num}, Fret {fret_num}: {note_name}")
                    notes.append((note_name, note_idx))
                notes.sort(key=lambda x: x[1])
                note_idx = [note[1] for note in notes][::-1]
                notes = [note[0] for note in notes][::-1] # reverse the list to get the highest note index first
                # handle chord, interval, or single note at the same time
                best_score = float('-inf')
                best_chord_name = 'unknown'

                for i in range(len(notes)):
                    intervals = [(NOTES.index(note) - NOTES.index(notes[i])) % 12 for note in notes]
                    chord_name, score = score_chord(intervals, root_name=notes[i])
                    score += INVERTED_SCORE[i]
                    if score > best_score:
                        best_score = score
                        best_chord_name = chord_name
                
                if self.debug:
                    print(f"Pos: {pos}, Duration: {duration}, Notes: {notes}, Best Chord: {best_chord_name}, Score: {best_score}")
                
                content.append({'pos': pos, 'duration': duration, 'notes': notes, 'note_idx': note_idx, 'chord_name': best_chord_name})
            else:
                content.append({'pos': pos, 'duration': duration, 'notes': [], 'note_idx': [], 'chord_name': ''})

        content = self.assign_picking(content)
        
        return content

    def assign_picking(self, content):
        current_picking = 'down'  # 初始 picking direction

        # alternative picking pattern:
        for i, item in enumerate(content):
            pos = item['pos']
            if pos % 6 == 0:
                current_picking = 'down'
            elif pos % 6 == 3:
                current_picking = 'up'
            else:
                # alternate picking
                current_picking = 'up' if current_picking == 'down' else 'down'
            
            content[i]['picking'] = current_picking
        return content

    def get_note_name(self, string_num, fret_num, tuning, effect=None):
        # consider effect, such as bending
        if effect:
            if effect.bend:
                fret_num += effect.bend.points[-1].value // 2 # bend points are in 1/2 semitones
            # if effect.slides: # slide is not handled yet
            #     print(effect.slides)
        note_idx = tuning[string_num].value + fret_num
        return NOTES[note_idx % len(NOTES)], note_idx # 0 is C, 1 is C#, 2 is D, etc.        

    def duration_to_units(self, duration, is_dotted=False):
        base_duration = TIME_RESOLUTION // duration if duration > 0 else 1
        if is_dotted:
            return base_duration + base_duration // 2
        else:
            return base_duration

    def chord_to_relative_chord(self, chord_name, key):
        # chord_name: str, e.g. 'Fmaj7', or single note name, e.g. 'F', or interval name, e.g. 'F M3'
        # key: (root, mode), e.g. F, major
        # returns: str, relative chord name, e.g. 'I7', single note name, e.g. '1', interval name, e.g. '1 M3'
        # detection (ugly but useful): if chord_name len ==1 -> single note
        #                           if chord_name has space -> interval
        #                           else -> chord
        key_idx = NOTES.index(key[0])
        if len(chord_name) == 0:
            return ''
        
        root_note = chord_name[0]
        function_name = chord_name[1:]
        if len(chord_name) > 1 and chord_name[1] in ['#', 'b']:
            root_note += chord_name[1]
            function_name = chord_name[2:]
        
        if len(function_name) == 0:
            # single note
            note_idx = NOTES.index(root_note)
            relative_note_idx = (note_idx - key_idx) % 12
            return RELATIVE_NOTES[relative_note_idx]
        elif function_name[0] == ' ':
            # interval
            base_note, interval = chord_name.split(' ')
            base_note_idx = NOTES.index(base_note)
            relative_base_note_idx = (base_note_idx - key_idx) % 12
            return RELATIVE_NOTES[relative_base_note_idx] + ' ' + interval
        else:
            # chord
            root, quality = chord_name[0], chord_name[1:]
            if chord_name[0] == '#':
                root += '#'
            elif chord_name[0] == 'b':
                root += 'b'
            relative_root = (NOTES.index(root) - key_idx) % 12
            root = SCALE_DEGREE[relative_root]
            for quality_name, quality_dict in QUALITY_RULES.items():
                if quality_name in quality:
                    # replace root with scale degree with specific case, and add quality suffix
                    root = root.lower() if quality_dict['case'] == 'lower' else root.upper()
                    # replace the matched part in quality with the new quality suffix, e.g. 'aug' -> '+'
                    quality = quality.replace(quality_name, quality_dict['suffix'])

            return root + quality

class KeyTracker:
    def __init__(self, alpha=0.2, change_threshold=0.8, use_ks=True):
        self.alpha = alpha
        self.change_threshold = change_threshold
        self.use_ks = use_ks

    def track(self, measures_notes_with_duration):
        """
        measures_notes_with_duration: list[list[(note_name, duration)]]
        returns: list[(root, mode)]
        """
        # step 1: raw scores per measure
        raw_scores = []
        for notes_with_duration in measures_notes_with_duration:
            score_dict = safe_identify_keys(notes_with_duration, use_ks=self.use_ks)
            raw_scores.append(score_dict)

        # step 2: forward EMA
        forward = self._ema(raw_scores)

        # step 3: backward EMA
        backward = list(reversed(self._ema(list(reversed(raw_scores)))))

        # step 4: combine EMA
        smoothed = []
        for f, b in zip(forward, backward):
            combined = {}
            for root in NOTES:
                combined[root] = 0.5 * f.get(root, 0.0) + 0.5 * b.get(root, 0.0)
            smoothed.append(combined)
        
        # step 5: hysteresis on root, then choose best mode
        return self._select_keys(smoothed, raw_scores)

    def _ema(self, score_seq):
        """
        score_seq: list[dict[root][mode/tonality] -> score]
        Returns: list[dict[root] -> EMA score]
        """
        ema_seq = []
        prev = {root: 0.0 for root in NOTES}  # 初始化所有 root
        
        for scores in score_seq:
            curr = {}
            for root in NOTES:
                s = 0.0
                if root in scores:
                    val = scores[root]
                    if isinstance(val, dict) and val:
                        # 如果是 dict，取最高分的 mode/tonality
                        s = max(val.values())
                    elif isinstance(val, (int, float)):
                        # 如果是数值，直接使用
                        s = val
                # EMA: current = alpha * new + (1 - alpha) * previous
                curr[root] = self.alpha * s + (1 - self.alpha) * prev[root]
            ema_seq.append(dict(curr))
            prev = dict(curr)
        return ema_seq

    def _select_keys(self, smoothed_scores, raw_scores_list):
        """
        smoothed_scores: list[dict[root] -> EMA score]
        raw_scores_list: list[dict[root][mode/tonality] -> score]
        Returns: list[(root, mode)]
        """
        keys_modes = []
        prev_key = None  # (root, mode)

        for idx, root_scores in enumerate(smoothed_scores):
            # 應用 BOOST_MAP: 根據前一個 measure 的 key 對所有可能的 key 加分
            boosted_scores = self._apply_boost_map(root_scores, prev_key, raw_scores_list[idx])
            
            # 選出 EMA score 最好的 root（考慮 BOOST_MAP 加分後）
            best_root = max(boosted_scores.items(), key=lambda x: x[1])[0]

            # hysteresis: 只有當新 root 的分數明顯更高時才切換
            if prev_key is None:
                current_root = best_root
            else:
                prev_root = prev_key[0]
                if boosted_scores[best_root] > boosted_scores[prev_root] + self.change_threshold:
                    current_root = best_root
                else:
                    current_root = prev_root

            # 從原始分數中選出該 root 的最佳 mode/tonality
            measure_raw = raw_scores_list[idx]
            modes_for_root = measure_raw.get(current_root, {})
            
            if modes_for_root:
                best_mode = max(modes_for_root.items(), key=lambda x: x[1])[0]
            else:
                # fallback: 根據 use_ks 選擇預設 mode
                if self.use_ks:
                    # KS 只有 major 和 minor
                    best_mode = 'major'  # 預設 major
                else:
                    # 使用 SCALE_PRIOR 中優先級最高的
                    best_mode = max(SCALE_PRIOR.keys(), key=lambda m: SCALE_PRIOR[m])

            keys_modes.append((current_root, best_mode))
            prev_key = (current_root, best_mode)

        return keys_modes

    def _apply_boost_map(self, root_scores, prev_key, raw_scores):
        """
        根據前一個 measure 的 key，對所有可能的 key 應用 BOOST_MAP 加分
        
        Args:
            root_scores: dict[root] -> EMA score
            prev_key: (root, mode) 或 None
            raw_scores: dict[root][mode/tonality] -> score
        
        Returns:
            dict[root] -> boosted score
        """
        boosted = dict(root_scores)
        
        if prev_key is None:
            return boosted
        
        prev_root, prev_mode = prev_key
        prev_root_idx = NOTES.index(prev_root)
        
        # 對每個可能的 root 計算與前一個 key 的關係並應用加分
        for root in NOTES:
            root_idx = NOTES.index(root)
            
            # 計算半音距離（考慮循環）
            semitone_diff = (root_idx - prev_root_idx) % 12
            if semitone_diff > 6:
                semitone_diff = semitone_diff - 12  # 取較短的距離
            
            # 檢查是否是平行大小調（相同 root，不同 mode）
            is_parallel = (root == prev_root)
            
            # 檢查是否是相對大小調
            # 相對大小調：大調的相對小調是向下 3 個半音，小調的相對大調是向上 3 個半音
            is_relative = False
            # 判斷前一個 mode 是大調還是小調
            is_prev_major = prev_mode == 'major' or prev_mode.startswith('major')
            is_prev_minor = prev_mode in ['minor', 'natural_minor'] or prev_mode.startswith('minor')
            
            if is_prev_major:
                # 大調的相對小調：向下 3 個半音（或向上 9 個半音）
                relative_minor_idx = (prev_root_idx + 9) % 12
                if root_idx == relative_minor_idx:
                    # 檢查 raw_scores 中是否有 minor mode
                    root_modes = raw_scores.get(root, {})
                    minor_modes = ['minor', 'natural_minor', 'harmonic_minor', 'melodic_minor']
                    if any(mode in minor_modes or mode.startswith('minor') for mode in root_modes.keys()):
                        is_relative = True
            elif is_prev_minor:
                # 小調的相對大調：向上 3 個半音
                relative_major_idx = (prev_root_idx + 3) % 12
                if root_idx == relative_major_idx:
                    # 檢查 raw_scores 中是否有 major mode
                    root_modes = raw_scores.get(root, {})
                    if 'major' in root_modes or any(mode.startswith('major') for mode in root_modes.keys()):
                        is_relative = True
            
            # 應用 BOOST_MAP
            boost = 0.0
            
            # 平行大小調
            if is_parallel:
                boost += BOOST_MAP.get('parallel', 0.0)
            
            # 相對大小調
            if is_relative:
                boost += BOOST_MAP.get('relative', 0.0)
            
            # 半音/全音/五度關係（如果不是平行或相對）
            if not is_parallel and not is_relative:
                # semitone_diff 已經標準化到 [-6, 6] 範圍
                if semitone_diff in BOOST_MAP:
                    boost += BOOST_MAP[semitone_diff]
            
            boosted[root] += boost
        
        return boosted


if __name__ == "__main__":
    gp_file = "test_files/Yorushika-Say It. _  言って。-07-31-2025.gp5"
    # gp_file = "test_files/siinamota-少女A _ Young Girl A-03-23-2025.gp5"
    # gp_file = "test_files/Bobby Helms-Jingle Bell Rock-12-19-2025.gp5"
    gp_data = guitarpro.parse(gp_file)
    simple_tab = SimpleScore(gp_data, debug=False, use_ks=True)
    all_content, all_keys = simple_tab.generate_simple_score()
    print(all_content[0][:5])
    print(all_keys)