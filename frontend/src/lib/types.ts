export interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export interface MeetingListItem {
  id: number;
  title: string;
  meeting_date: string;
  source_type: string;
  duration_seconds: number;
  status: string;
  progress: number;
  tags: string[];
  series_id?: number | null;
  decision_count: number;
  action_item_count: number;
  avg_consensus_score: number;
  false_consensus_count: number;
}

export interface TranscriptSegment {
  id: number;
  segment_index: number;
  speaker: string;
  start_time: number;
  end_time: number;
  text: string;
}

export interface StanceTag {
  id: number;
  segment_index: number;
  speaker: string;
  timestamp_start: number;
  quote: string;
  stance: "PROPOSE" | "AGREE" | "OBJECT" | "QUESTION" | "DEFER" | "NEUTRAL";
  hedging_score: number;
  rationale: string;
}

export interface Objection {
  id: number;
  segment_index: number;
  speaker: string;
  timestamp_start: number;
  quote: string;
  resolution_status: "answered" | "conceded" | "ignored";
  resolved_by_segment_index: number | null;
  explanation: string;
}

export interface DecisionFlag {
  id: number;
  decision_id: number;
  prior_decision_id: number | null;
  flag_type: "REVERSAL" | "REPEAT" | "DRIFT";
  similarity_score: number;
  explanation: string;
  created_at: string;
}

export interface Decision {
  id: number;
  meeting_id: number;
  topic: string;
  statement: string;
  source_quote: string;
  speaker: string | null;
  segment_index: number;
  timestamp_start: number;
  timestamp_end: number;
  grounding_score: number;
  possible_hallucination: boolean;
  consensus_label: "EXPLICIT" | "IMPLICIT" | "CONTESTED" | "FALSE_CONSENSUS";
  consensus_score: number;
  consensus_breakdown: Record<string, any> | null;
  review_status: string;
  stance_tags: StanceTag[];
  objections: Objection[];
  flags: DecisionFlag[];
}

export interface ActionItem {
  id: number;
  meeting_id: number;
  task_text: string;
  owner: string | null;
  due_date_text: string | null;
  source_quote: string;
  speaker: string | null;
  segment_index: number;
  timestamp_start: number;
  timestamp_end: number;
  grounding_score: number;
  possible_hallucination: boolean;
  commitment_type: "FIRM" | "SOFT" | "ASSIGNED-BY-OTHERS";
  confidence: number;
  needs_clarification: boolean;
  commitment_signals: Record<string, any> | null;
  is_zombie: boolean;
  occurrence_count: number;
  review_status: string;
}

export interface MeetingReview {
  id: number;
  title: string;
  meeting_date: string;
  source_type: string;
  audio_url: string | null;
  duration_seconds: number;
  status: string;
  progress: number;
  status_message: string;
  series_id?: number | null;
  tags: string[];
  summary: {
    overview: string;
    key_topics: string[];
    talk_time_share: Record<string, number>;
  } | null;
  segments: TranscriptSegment[];
  decisions: Decision[];
  action_items: ActionItem[];
  commitments?: CommitmentRecord[];
}

export interface SeriesItem {
  id: number;
  name: string;
  description: string;
  created_at: string;
  meeting_count: number;
  commitment_count: number;
  follow_through_rate: number;
}

export interface CommitmentRecord {
  id: number;
  meeting_id: number;
  meeting_title: string | null;
  series_id: number | null;
  decision_id: number | null;
  task: string;
  owner: string | null;
  deadline: string | null;
  deliverable: string;
  source_timestamp: number;
  source_quote: string;
  segment_index: number;
  clarity_score: number;
  clarity_breakdown: Record<string, any> | null;
  is_vague: boolean;
  vague_reason: string | null;
  suggested_rewrite: string | null;
  status: "Open" | "Done" | "Discussed" | "Dropped" | "Silently Ignored";
  evidence_snippet: string | null;
  evidence_timestamp: number | null;
  evidence_meeting_id: number | null;
  evidence_meeting_title: string | null;
  similarity_score: number | null;
  followup_rationale: string | null;
  created_at: string;
  updated_at: string;
}

export interface DecisionFollowThrough {
  decision_id: number;
  meeting_id: number;
  meeting_title: string;
  topic: string;
  statement: string;
  consensus_label: string;
  consensus_score: number;
  agreement_was_real: boolean;
  followed_through_status: string;
  linked_commitments: CommitmentRecord[];
}

export interface SeriesCommitmentsData {
  series: SeriesItem;
  follow_through_rate: number;
  status_counts: Record<string, number>;
  commitments: CommitmentRecord[];
  decisions_with_followthrough: DecisionFollowThrough[];
}

export interface MinutesAgendaTopic {
  topic: string;
  timestamp: string;
  start_seconds: number;
  discussion_points: string[];
}

export interface MinutesDecisionItem {
  statement: string;
  consensus_label: string;
  consensus_assessment: string;
  consensus_score: number;
}

export interface MinutesActionItem {
  task: string;
  owner: string;
  deadline: string;
  clarity_score: number;
}

export interface MinutesContent {
  title: string;
  date: string;
  duration: string;
  attendees: string[];
  agenda_topics: MinutesAgendaTopic[];
  decisions: MinutesDecisionItem[];
  action_items: MinutesActionItem[];
  open_issues: string[];
  next_meeting_date: string;
}

export interface MinutesRecord {
  id: number;
  meeting_id: number;
  content: MinutesContent;
  created_at: string;
  updated_at: string;
}

export interface TaskItem {
  id: number;
  action_item_id: number | null;
  meeting_id: number | null;
  assignee_id: number | null;
  owner_name: string | null;
  title: string;
  description: string;
  status: "Todo" | "In Progress" | "Done" | "Blocked";
  priority: "Low" | "Medium" | "High" | "Critical";
  due_date: string | null;
  is_zombie: boolean;
  occurrence_count: number;
  commitment_type: string;
  commitment_confidence: number;
  completed_on_time: boolean | null;
}

export interface DashboardOverview {
  total_meetings: number;
  total_decisions: number;
  decisions_at_risk_count: number;
  zombie_tasks_count: number;
  commitment_integrity_score: number;
  avg_grounding_score: number;
  avg_consensus_score: number;
  per_meeting_metrics: Array<{
    meeting_id: number;
    title: string;
    meeting_date: string;
    decision_density: number;
    action_item_clarity_pct: number;
    avg_grounding_score: number;
    avg_consensus_score: number;
    drift_flag_count: number;
    false_consensus_count: number;
    zombie_count: number;
    talk_time_share: Record<string, number>;
  }>;
  team_trend: Array<{
    period: string;
    commitment_integrity_score: number;
    avg_consensus_score: number;
    firm_commitments: number;
    completed_on_time: number;
  }>;
  zombie_tasks: Array<any>;
  decisions_at_risk: Array<any>;
}

export interface EvaluationResults {
  dataset_sources: string[];
  total_examples: number;
  methods: Array<{
    method: string;
    precision: number;
    recall: number;
    f1_macro: number;
    cohens_kappa: number;
    accuracy: number;
    sample_count: number;
    labels: string[];
    confusion_matrix: number[][];
  }>;
  ablations: Array<{
    ablated_component: string;
    f1_macro: number;
    f1_delta: number;
    cohens_kappa: number;
  }>;
  markdown_table: string;
  csv_path: string;
}
