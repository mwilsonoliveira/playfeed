export interface Article {
  id: string;
  title: string;
  url: string;
  source_id: string;
  source_name: string;
  language: string;
  published_at: string;
  image_url: string | null;
  excerpt?: string | null;
  author?: string | null;
  image_credit?: string | null;
  thumbnail_license?: string | null;
}

export interface Source {
  id: string;
  name: string;
  language: string;
  homepage: string;
  enabled: boolean;
  last_success_at: string | null;
  last_error: string | null;
}

export interface Feed {
  items: Article[];
  total: number;
  offset: number;
  limit: number;
  revision: number;
  last_checked_at: string | null;
  last_success_at: string | null;
  sources: Source[];
}

export interface RevisionEvent {
  revision: number;
}

export interface Giveaway {
  id: number;
  title: string;
  platforms: string[];
  published_at: string;
  ends_at: string | null;
  url: string;
}

export interface GiveawayFeed {
  items: Giveaway[];
  last_success_at: string | null;
  last_error: string | null;
  stale: boolean;
}
