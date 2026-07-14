/**
 * Line Colors — ATM Tram Network
 * Distinct color palette for 17 tram lines
 */
const LINE_COLORS = {
  'T1':  '#E6194B',
  'T2':  '#3CB44B',
  'T3':  '#FFE119',
  'T4':  '#4363D8',
  'T5':  '#F58231',
  'T7':  '#911EB4',
  'T9':  '#42D4F4',
  'T10': '#F032E6',
  'T12': '#BFEF45',
  'T14': '#FABED4',
  'T15': '#469990',
  'T16': '#DCBEFF',
  'T19': '#9A6324',
  'T24': '#800000',
  'T27': '#AAFFC3',
  'T31': '#808000',
  'T33': '#000075',
};

/**
 * Community colors (tab20-inspired for up to 20 communities)
 */
const COMMUNITY_COLORS = [
  '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
  '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf',
  '#aec7e8', '#ffbb78', '#98df8a', '#ff9896', '#c5b0d5',
  '#c49c94', '#f7b6d2', '#c7c7c7', '#dbdb8d', '#9edae5',
];

/**
 * Get a readable text color (white or dark) for a given background color
 */
function getContrastColor(hex) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return luminance > 0.5 ? '#1a1a2e' : '#ffffff';
}
