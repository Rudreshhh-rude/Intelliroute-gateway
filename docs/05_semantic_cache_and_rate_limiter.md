# IntelliRoute Subsystem 05: Semantic Cache & Token Rate Limiter

## Overview

The **Semantic Cache** and **Token Rate Limiter** protect system responsiveness and budget integrity under heavy enterprise traffic:

1. **Semantic Cache**: Intercepts redundant queries by computing cosine similarity against historical query-response pairs.
1. **Token Rate Limiter**: Enforces per-API-key request frequency limits using a Token Bucket algorithm backed by Redis (or an in-memory fallback).

______________________________________________________________________

## Key Modules & Code Source

- **Semantic Cache**: \[backend/app/services/cache.py\](file:///c:/PROJECTS/intelliroute/backend/app/services/cache.py)
- **Rate Limiter**: \[backend/app/services/rate_limiter.py\](file:///c:/PROJECTS/intelliroute/backend/app/services/rate_limiter.py)

______________________________________________________________________

## 1. Semantic Cache (`SemanticCache`)

```mermaid
flowchart TD
    Q[User Query] --> LOOKUP[ChromaDB Cache Collection Query]
    LOOKUP --> DIST[Compute Cosine Similarity: 1.0 - Distance]
    
    DIST --> SCORE{Similarity >= 0.85?}
    SCORE -->|Yes| HIT[Cache HIT\nReturn Stored Response\nLatency: <10ms | Cost: $0.00]
    SCORE -->|No| MISS[Cache MISS\nProceed to RAG & Agent Pipeline]
    
    MISS --> EXEC[Agent Computes Response]
    EXEC --> UPDATE[Cache Update: Store Query & Response]
    UPDATE --> EVICT{Total Count > Max Size?}
    EVICT -->|Yes| DELETE[Evict Oldest Timestamp Entry]
    EVICT -->|No| OK[Done]
```

### Technical Details

- **Vector Collection**: Dedicated ChromaDB collection `intelliroute_cache`.
- **Distance Metric**: Configured with `hnsw:space: cosine`.
- **Cosine Similarity Formula**:
  $$\\text{Similarity} = 1.0 - \\text{Cosine Distance}$$
- **Threshold**: Default `0.85`. Queries matching with similarity $\\ge 0.85$ bypass RAG retrieval and LLM model invocation entirely.
- **Eviction Policy**: Enforces maximum cache capacity (`max_size=1000`). When total count exceeds `max_size`, queries metadata timestamps, sorts items ascending (oldest first), and evicts stale records.

______________________________________________________________________

## 2. Token Bucket Rate Limiter (`RateLimiter`)

Implements per-API-key rate limiting to prevent API abuse and quota exhaustion.

### Algorithm Specifications

- **Burst Limit (Capacity)**: 60 tokens (allows up to 60 immediate requests).
- **Refill Rate**: 1 token per second.
- **Cost Per Request**: 1.0 token.

### Hybrid Architecture

```mermaid
flowchart TD
    REQ[API Key Request] --> CHK{Redis Available?}
    
    CHK -->|Yes| REDIS[RedisRateLimiter\nExecute Atomic Lua Script]
    CHK -->|No| MEM[MemoryRateLimiter\nThread-Safe Python Lock]
    
    REDIS & MEM --> ALLOWED{Tokens >= 1.0?}
    ALLOWED -->|Yes| ACCEPT[Process Request]
    ALLOWED -->|No| BLOCK[HTTP 429 Rate Limit Exceeded]
```

#### A. Distributed Redis Backend (`RedisRateLimiter`)

Executes an atomic Lua script on a Redis instance (`REDIS_URL` environment variable):

```lua
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local now = tonumber(ARGV[3])

local last_updated = tonumber(redis.call('HGET', KEYS[1], 'last_updated')) or now
local tokens = tonumber(redis.call('HGET', KEYS[1], 'tokens')) or capacity

local elapsed = math.max(0, now - last_updated)
tokens = math.min(capacity, tokens + (elapsed * refill_rate))

local allowed = 0
if tokens >= 1.0 then
    tokens = tokens - 1.0
    allowed = 1
end

redis.call('HSET', KEYS[1], 'last_updated', now, 'tokens', tokens)
redis.call('EXPIRE', KEYS[1], 3600)

return {allowed, tostring(tokens)}
```

#### B. Local Memory Fallback (`TokenBucket`)

If Redis is unavailable, falls back to a thread-safe Python dictionary (`self.buckets`) where each key's `TokenBucket` is guarded by `threading.Lock`.
