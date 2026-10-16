export const commonZh = {
  'app.title': 'KWS 采集',
  'app.eyebrow': 'voice studio',
  'app.admin_link': '管理',
  'app.recording_badge': '录制中',
  'app.loading': '加载中…',

  'locale.zh': '中文',
  'locale.en': 'English',
  'locale.switch_label': '语言',

  'category.positive': '正样本（完整唤醒词）',
  'category.near_negative': '近音负样本',
  'category.incomplete': '不完整唤醒',
  'category.free_speech': '自由说话',
  'category.explicit': '明确',
  'category.vague': '模糊',
  'category.dialect': '方言变体',
  'category.legend':
    '**七个类别说明：**\n' +
    '- **正样本**：完整、标准地说出目标唤醒词，是模型要识别的目标。\n' +
    '- **近音负样本**：与唤醒词发音接近但**不应该**触发的短语，用来测模型抗误唤醒能力。\n' +
    '- **不完整唤醒**：唤醒词的一部分，不应该触发唤醒。\n' +
    '- **自由说话**：连续说约 5 秒、内容中**不包含**唤醒词，模拟日常对话场景，评估误唤醒率。\n' +
    '- **明确**：发音清晰、吐字明确的样本（词条由管理员在后台配置）。\n' +
    '- **模糊**：发音含糊、口齿不清的样本（词条由管理员在后台配置）。\n' +
    '- **方言变体**：带方言口音或用词的样本（词条由管理员在后台配置）。',

  'gender.male': '男',
  'gender.female': '女',
  'age.lt18': '18 岁以下',
  'age.18_25': '18~25',
  'age.26_35': '26~35',
  'age.36_45': '36~45',
  'age.46_60': '46~60',
  'age.gt60': '60 岁以上',
  'env.office': '办公室',
  'env.home': '家中',
  'env.outdoor': '户外',
  'env.noisy': '嘈杂环境',
  'mic.near': '近 (<10cm)',
  'mic.mid': '中 (15-25cm)',
  'mic.far': '远 (>30cm)'
} as const;

export const commonEn: Record<keyof typeof commonZh, string> = {
  'app.title': 'KWS Studio',
  'app.eyebrow': 'voice studio',
  'app.admin_link': 'Admin',
  'app.recording_badge': 'Recording',
  'app.loading': 'Loading…',

  'locale.zh': '中文',
  'locale.en': 'English',
  'locale.switch_label': 'Language',

  'category.positive': 'Positive (full wake word)',
  'category.near_negative': 'Near-miss negative',
  'category.incomplete': 'Incomplete wake word',
  'category.free_speech': 'Free speech',
  'category.explicit': 'Explicit',
  'category.vague': 'Vague',
  'category.dialect': 'Dialect variant',
  'category.legend':
    '**What the seven categories are for:**\n' +
    '- **Positive**: the full wake word, spoken plainly. This is what the model must fire on.\n' +
    '- **Near-miss negative**: a phrase close to the wake word that must **not** fire it. Measures false-accept resistance.\n' +
    '- **Incomplete wake word**: part of the wake word. It must not fire.\n' +
    '- **Free speech**: about five seconds of continuous speech with **no** wake word in it, for measuring false accepts in ordinary conversation.\n' +
    '- **Explicit**: clearly and precisely pronounced takes (the admin sets the prompts).\n' +
    '- **Vague**: mumbled or slurred takes (the admin sets the prompts).\n' +
    '- **Dialect**: takes with a regional accent or wording (the admin sets the prompts).',

  'gender.male': 'Male',
  'gender.female': 'Female',
  'age.lt18': 'Under 18',
  'age.18_25': '18~25',
  'age.26_35': '26~35',
  'age.36_45': '36~45',
  'age.46_60': '46~60',
  'age.gt60': 'Over 60',
  'env.office': 'Office',
  'env.home': 'Home',
  'env.outdoor': 'Outdoors',
  'env.noisy': 'Noisy environment',
  'mic.near': 'Close (<10cm)',
  'mic.mid': 'Medium (15-25cm)',
  'mic.far': 'Far (>30cm)'
};
