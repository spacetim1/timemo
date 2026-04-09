-- TiMemo Database Migration
-- Run this in your Supabase SQL Editor after creating a project
-- ============================================================

-- 1. user_memories: stable identity data (long-term memory)
CREATE TABLE user_memories (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid UNIQUE NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  profile_type text NOT NULL DEFAULT 'reliable',
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

-- Auto-update updated_at
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER user_memories_updated_at
  BEFORE UPDATE ON user_memories
  FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- 2. messages: chat history (working memory)
CREATE TABLE messages (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  role text NOT NULL CHECK (role IN ('user', 'assistant')),
  content text NOT NULL,
  current_task text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_messages_user_date ON messages (user_id, created_at DESC);

-- 3. daily_summaries: compressed long-term memory
CREATE TABLE daily_summaries (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  date date NOT NULL,
  tasks_discussed text[] DEFAULT '{}',
  tasks_completed text[] DEFAULT '{}',
  tasks_stalled text[] DEFAULT '{}',
  mood_signal text,
  interventions_used text[] DEFAULT '{}',
  intervention_effectiveness jsonb DEFAULT '{}'::jsonb,
  key_insights text,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (user_id, date)
);

CREATE INDEX idx_daily_summaries_user_date ON daily_summaries (user_id, date DESC);

-- 4. feedback: emotional memory
CREATE TABLE feedback (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  message_id uuid NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
  rating text NOT NULL CHECK (rating IN ('positive', 'negative')),
  profile_type text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- ============================================================
-- Row-Level Security: users can only access their own data
-- ============================================================

ALTER TABLE user_memories ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE daily_summaries ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;

-- user_memories policies
CREATE POLICY "users_own_memories_select" ON user_memories
  FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY "users_own_memories_insert" ON user_memories
  FOR INSERT WITH CHECK (auth.uid() = user_id);
CREATE POLICY "users_own_memories_update" ON user_memories
  FOR UPDATE USING (auth.uid() = user_id);

-- messages policies
CREATE POLICY "users_own_messages_select" ON messages
  FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY "users_own_messages_insert" ON messages
  FOR INSERT WITH CHECK (auth.uid() = user_id);

-- daily_summaries policies
CREATE POLICY "users_own_summaries_select" ON daily_summaries
  FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY "users_own_summaries_insert" ON daily_summaries
  FOR INSERT WITH CHECK (auth.uid() = user_id);
CREATE POLICY "users_own_summaries_update" ON daily_summaries
  FOR UPDATE USING (auth.uid() = user_id);

-- feedback policies
CREATE POLICY "users_own_feedback_select" ON feedback
  FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY "users_own_feedback_insert" ON feedback
  FOR INSERT WITH CHECK (auth.uid() = user_id);
