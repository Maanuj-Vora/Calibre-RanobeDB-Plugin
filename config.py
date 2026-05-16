from calibre.utils.config import JSONConfig

prefs = JSONConfig('plugins/ranobedb')
prefs.defaults['preferred_lang'] = 'en'
prefs.defaults['use_romaji_title'] = False
prefs.defaults['max_results'] = 5

LANGUAGES = [
    ('', 'Any'),
    ('en', 'English'),
    ('ja', 'Japanese'),
    ('ko', 'Korean'),
    ('zh-Hans', 'Chinese (Simp.)'),
    ('zh-Hant', 'Chinese (Trad.)'),
    ('es', 'Spanish'),
    ('de', 'German'),
    ('pl', 'Polish'),
]

def create_config_widget():
    from qt.core import QWidget, QFormLayout, QComboBox, QSpinBox, QCheckBox

    w = QWidget()
    lay = QFormLayout()
    w.setLayout(lay)
    w.lang = QComboBox()
    for code, label in LANGUAGES:
        if code:
            w.lang.addItem(f'{label} ({code})', code)
        else:
            w.lang.addItem(label, code)
    idx = w.lang.findData(prefs['preferred_lang'])
    if idx >= 0:
        w.lang.setCurrentIndex(idx)
    lay.addRow('Search language:', w.lang)
    w.romaji = QCheckBox('Use romanized (romaji) titles')
    w.romaji.setChecked(prefs['use_romaji_title'])
    lay.addRow(w.romaji)
    w.max_hits = QSpinBox()
    w.max_hits.setRange(1, 25)
    w.max_hits.setValue(prefs['max_results'])
    lay.addRow('Max results:', w.max_hits)

    return w

def save_config(w):
    prefs['preferred_lang'] = w.lang.currentData()
    prefs['use_romaji_title'] = w.romaji.isChecked()
    prefs['max_results'] = w.max_hits.value()
