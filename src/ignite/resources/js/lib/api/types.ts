export interface User {
  id: number;
  name: string;
  username: string;
  email: string;
  created_at: string;
  invitation_pending?: boolean;
}

export type UserProfile = Pick<User, "name" | "username" | "created_at">;

export interface UserActivity {
  id: number;
  action: string;
  details: Record<string, string | number> | null;
  occurred_at: string;
  actor_name: string | null;
}

export interface UserActivityPage {
  data: UserActivity[];
  total: number;
}

export interface AuthResponse {
  token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface LoginInput {
  email: string;
  password: string;
}

export interface RegisterInput {
  name: string;
  email: string;
  password: string;
}

export interface CreateUserInput {
  name: string;
  email: string;
}

export interface SetPasswordInput {
  token: string;
  password: string;
}

export interface RequestPasswordResetInput {
  email: string;
}

export interface CompletePasswordResetInput {
  token: string;
  password: string;
}

export interface UpdateUserInput {
  name?: string | null;
  email?: string | null;
  password?: string | null;
}

export type FieldErrors = Record<string, string[]>;

// Type alias: query parameter maps need an implicit index signature.
// eslint-disable-next-line @typescript-eslint/consistent-type-definitions
export type Page = {
  limit?: number;
  offset?: number;
};

export interface Channel {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  user_id: number;
  created_at: string;
  updated_at: string;
}

interface UserReference {
  id: number;
  name: string;
  username: string;
}

export interface Thread {
  id: number;
  channel_id: number;
  channel_slug: string;
  title: string;
  slug: string;
  body: string;
  author: UserReference;
  assigned_to: UserReference | null;
  created_at: string;
  updated_at: string;
}

export interface Reply {
  id: number;
  thread_id: number;
  author: UserReference;
  body: string;
  created_at: string;
  updated_at: string;
}

export type TicketStatus = "open" | "pending" | "resolved" | "closed";

export type TicketPriority = "low" | "normal" | "high" | "urgent";

export interface Ticket {
  id: number;
  number: number;
  requester: UserReference;
  assigned_to: UserReference | null;
  title: string;
  category: string | null;
  team: string | null;
  source: string;
  status: TicketStatus;
  priority: TicketPriority;
  resolved_at: string | null;
  closed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface TicketMessage {
  id: number;
  author: UserReference | null;
  body: string;
  is_internal: boolean;
  created_at: string;
}

export interface TicketStatusHistory {
  id: number;
  actor: UserReference | null;
  from_status: TicketStatus | null;
  to_status: TicketStatus;
  created_at: string;
}

export interface Role {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface PermissionOptions {
  resources: string[];
  actions: string[];
}

export interface Permission {
  id: number;
  name: string;
  resource: string;
  action: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

interface Model {
  id: string;
  name: string;
  provider: string;
}

export interface ModelCatalog {
  default: string | null;
  data: Model[];
}

export type WorkflowStatus =
  "queued" | "running" | "completed" | "failed" | "cancelled";

export type WorkflowPurpose =
  | "prompt"
  | "classify"
  | "draft_reply"
  | "summarize"
  | "retrieve_answer"
  | "agent_task";

export interface WorkflowRun {
  run_id: string;
  status: WorkflowStatus | null;
  prompt: string | null;
  model: string | null;
  response: string | null;
  error: string | null;
  input_tokens?: number | null;
  output_tokens?: number | null;
  purpose?: WorkflowPurpose | null;
  provider?: string | null;
  ticket_id?: number | null;
  conversation_id?: number | null;
  input_data?: Record<string, unknown> | null;
  output_data?: Record<string, unknown> | null;
  correlation_id?: string | null;
  job_id?: string | null;
  execution_id?: string | null;
  prompt_version?: string | null;
  started_at?: string | null;
  finished_at?: string | null;
  duration_ms?: number | null;
  attempt_count?: number | null;
  error_code?: string | null;
}

export interface KnowledgeBase {
  id: number;
  name: string;
  description: string | null;
}

export interface KnowledgeSource {
  id: number;
  knowledge_base_id: number;
  name: string;
  source_type: "manual" | "upload" | "url";
  status: "pending" | "ready" | "failed" | "disabled";
  content_type: string | null;
  origin_uri: string | null;
  version: number;
  checksum: string | null;
  enabled: boolean;
  last_synced_at: string | null;
  ingestion_error: string | null;
  document_count: number;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeDocument {
  id: number;
  source_id: number;
  title: string;
  content: string | null;
  content_type: string | null;
  origin_uri: string | null;
  version: number;
  checksum: string;
  metadata: Record<string, string | number | boolean | null>;
  processed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Collection<T> {
  data: T[];
}
