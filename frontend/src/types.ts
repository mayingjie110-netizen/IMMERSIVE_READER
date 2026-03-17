export type StrengthMode = "conservative" | "balanced" | "aggressive";
export type DisplayMode = "en_zh" | "english_only" | "zh_highlight";

export interface VocabEntry {
  id: string;
  lemmaEn: string;
  pos: string;
  glossZh: string;
  glossTokens: string[];
}

export interface TransformConfig {
  strength: StrengthMode;
  displayMode: DisplayMode;
  minConfidence?: number;
  phraseMaxN: number;
}

export interface Replacement {
  id: string;
  start: number;
  end: number;
  sourceZh: string;
  targetEn: string;
  pos: string;
  score: number;
  renderMode: DisplayMode;
  renderedText: string;
  glossZh: string;
}

export interface TextToken {
  type: "plain" | "replacement";
  text: string;
  replacementId?: string;
}

export interface TransformStats {
  totalCandidates: number;
  totalReplacements: number;
  averageConfidence: number;
}

export interface TransformResult {
  tokens: TextToken[];
  replacements: Replacement[];
  stats: TransformStats;
  renderedText: string;
  originalText: string;
}

export interface ParseVocabResponse {
  entries: VocabEntry[];
  warnings: string[];
}

export interface PreviewResponse {
  replacements: Replacement[];
  stats: TransformStats;
}
