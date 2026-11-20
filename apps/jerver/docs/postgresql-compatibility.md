# PostgreSQL Compatibility Guide

> **Purpose**: Document PostgreSQL-specific features that are **NOT supported in H2**.
>
> **Policy**: These features MUST NOT be used in application code without explicit architecture review and policy change. H2 is used for development and testing; PostgreSQL for production. Code must work identically on both.

---

## ❌ Features NOT Supported in H2 (Production-Only)

### 1. Advanced JSON/JSONB Operations

<!--prettier-ignore-->
| Feature                            | PostgreSQL | H2  | Alternative                         |
| ---------------------------------- | ---------- | --- | ----------------------------------- |
| `jsonb` type                       | ✅ Native  | ❌  | Use `TEXT` + manual parsing         |
| `jsonb_set`, `jsonb_insert`        | ✅         | ❌  | Application-level JSON manipulation |
| `@>`, `<@` containment operators   | ✅         | ❌  | Application logic                   |
| `jsonb_path_query` / SQL/JSON path | ✅         | ❌  | Not portable                        |
| GIN indexes on JSONB               | ✅         | ❌  | Not applicable                      |

**Impact**: Do not use JSONB columns for queryable data. Store JSON as `TEXT`/`CLOB` and parse in application layer.

---

### 2. Array Types & Operations

<!--prettier-ignore-->
| Feature                            | PostgreSQL | H2  | Alternative                   |
| ---------------------------------- | ---------- | --- | ----------------------------- |
| `INT[]`, `TEXT[]`, `UUID[]`        | ✅ Native  | ❌  | Use join tables (normalized)  |
| Array operators (`&&`, `@>`, `<@`) | ✅         | ❌  | Application logic             |
| `unnest()`, `array_agg()`          | ✅         | ❌  | Application-level aggregation |
| GIN indexes on arrays              | ✅         | ❌  | Not applicable                |

**Impact**: Use normalized relational design (join tables) instead of array columns.

---

### 3. Advanced Index Types

<!--prettier-ignore-->
| Feature                          | PostgreSQL | H2  | Alternative                          |
| -------------------------------- | ---------- | --- | ------------------------------------ |
| Partial indexes (`WHERE` clause) | ✅         | ❌  | Full indexes + application filtering |
| Expression indexes               | ✅         | ❌  | Computed columns / application logic |
| BRIN indexes                     | ✅         | ❌  | Standard B-tree                      |
| Covering indexes (`INCLUDE`)     | ✅ 11+     | ❌  | Composite indexes                    |
| GIN/GiST indexes                 | ✅         | ❌  | B-tree only                          |

**Impact**: Design indexes compatible with B-tree only. Avoid partial/expression indexes.

---

### 4. Partitioning & Tablespaces

<!--prettier-ignore-->
| Feature                  | PostgreSQL | H2  | Alternative                           |
| ------------------------ | ---------- | --- | ------------------------------------- |
| Declarative partitioning | ✅         | ❌  | Manual sharding / application routing |
| Tablespaces              | ✅         | ❌  | Single tablespace                     |

**Impact**: Do not use table partitioning. Handle data volume in application architecture.

---

### 5. Advanced Data Types

<!--prettier-ignore-->
| Feature | PostgreSQL | H2 | Alternative |
| --- | --- | --- | --- |
| `UUID` (native) | ✅ | ⚠️ `UUID` type exists but is different | Use `CHAR(36)` or `VARCHAR(36)` |
| `INET`, `CIDR`, `MACADDR` | ✅ | ❌ | `VARCHAR` |
| `TSVECTOR` / `TSQUERY` (full-text) | ✅ | ❌ | External search (Elasticsearch) |
| `ENUM` (native) | ✅ | ⚠️ Limited | Use `VARCHAR` with a `CHECK` constraint |
| `RANGE` types | ✅ | ❌ | Use separate start and end columns |
| Composite types | ✅ | ❌ | Use separate tables |

**Impact**: Use `VARCHAR`/`CHAR` with constraints instead of native types.

---

### 6. Window Functions & Advanced Analytics

<!--prettier-ignore-->
| Feature                       | PostgreSQL | H2         | Alternative                    |
| ----------------------------- | ---------- | ---------- | ------------------------------ |
| `RANGE`/`ROWS` frame clauses  | ✅ Full    | ⚠️ Limited | Application-level computation  |
| `DISTINCT` in aggregates      | ✅         | ❌         | Subqueries                     |
| `FILTER` clause on aggregates | ✅         | ❌         | `CASE WHEN` in aggregate       |
| Lateral joins (`LATERAL`)     | ✅         | ❌         | Subqueries / application logic |

**Impact**: Use basic window functions only (`ROW_NUMBER`, `RANK`, `LEAD`, `LAG` with default frame).

---

### 7. Concurrency & Locking

<!--prettier-ignore-->
| Feature                             | PostgreSQL | H2         | Alternative                  |
| ----------------------------------- | ---------- | ---------- | ---------------------------- |
| `SELECT ... FOR SHARE`              | ✅         | ❌         | `SELECT ... FOR UPDATE` only |
| `SKIP LOCKED`                       | ✅         | ❌         | Application-level queue      |
| `NOWAIT`                            | ✅         | ⚠️ Limited | Retry logic                  |
| Advisory locks (`pg_advisory_lock`) | ✅         | ❌         | Application-level locking    |

**Impact**: Use `@Version` optimistic locking (already implemented). Avoid pessimistic locking patterns.

---

### 8. DDL & Schema Management

<!--prettier-ignore-->
| Feature            | PostgreSQL | H2         | Alternative            |
| ------------------ | ---------- | ---------- | ---------------------- |
| `CREATE EXTENSION` | ✅         | ❌         | Not portable           |
| `COMMENT ON`       | ✅         | ⚠️ Limited | Documentation          |
| `SECURITY LABEL`   | ✅         | ❌         | Application-level auth |
| Event triggers     | ✅         | ❌         | Application listeners  |

**Impact**: Use Flyway for schema migrations (not H2-compatible). Manage schema in Flyway scripts only.

---

### 9. Procedural Languages

<!--prettier-ignore-->
| Feature            | PostgreSQL | H2  | Alternative             |
| ------------------ | ---------- | --- | ----------------------- |
| PL/pgSQL functions | ✅         | ❌  | Application services    |
| Stored procedures  | ✅         | ❌  | Spring services         |
| Triggers           | ✅         | ❌  | JPA lifecycle callbacks |

**Impact**: Keep all business logic in Java/Spring layer. No stored procedures or triggers.

---

### 10. Replication & High Availability

<!--prettier-ignore-->
| Feature                | PostgreSQL | H2         | Alternative               |
| ---------------------- | ---------- | ---------- | ------------------------- |
| Logical replication    | ✅         | ❌         | Application-level sync    |
| Streaming replication  | ✅         | ❌         | Infrastructure concern    |
| `pg_dump`/`pg_restore` | ✅         | ⚠️ Limited | Not for application logic |

**Impact**: Infrastructure concern - not application code.

---

## ⚠️ Features with DIFFERENT Behavior

### Auto-increment / Identity

<!--prettier-ignore-->
| PostgreSQL                                    | H2                            |
| --------------------------------------------- | ----------------------------- |
| `GENERATED ALWAYS AS IDENTITY` (SQL standard) | `AUTO_INCREMENT` / `IDENTITY` |
| `BIGSERIAL` / `SERIAL`                        | `BIGINT AUTO_INCREMENT`       |

**Use**: `@GeneratedValue(strategy = GenerationType.IDENTITY)` - works on both.

---

### UUID Generation

<!--prettier-ignore-->
| PostgreSQL                       | H2              |
| -------------------------------- | --------------- |
| `gen_random_uuid()` (pgcrypto)   | `RANDOM_UUID()` |
| `uuid_generate_v4()` (uuid-ossp) | Not available   |

**Use**: Application-side `UUID.randomUUID()` (already implemented in `@PrePersist`).

---

### Timestamp with Time Zone

<!--prettier-ignore-->
| PostgreSQL                    | H2                                         |
| ----------------------------- | ------------------------------------------ |
| `TIMESTAMPTZ` (stored as UTC) | `TIMESTAMP WITH TIME ZONE` (stored as UTC) |

**Use**: `OffsetDateTime` / `ZonedDateTime` with `@Column(columnDefinition = "TIMESTAMP WITH TIME ZONE")` - works on both.

---

### Case Sensitivity

<!--prettier-ignore-->
| PostgreSQL                               | H2                                      |
| ---------------------------------------- | --------------------------------------- |
| Identifiers case-sensitive unless quoted | Identifiers case-insensitive by default |

**Use**: Always quote identifiers in native queries or use JPA `@Table(name = "...")` with lowercase.

---

### String Concatenation

<!--prettier-ignore-->
| PostgreSQL      | H2                                           |
| --------------- | -------------------------------------------- |
| `\|\|` operator | `\|\|` operator (with `SET MODE PostgreSQL`) |

**Use**: `CONCAT()` function or application-level concatenation.

---

## ✅ Safe to Use (Portable)

These features work identically on H2 and PostgreSQL:

- **Basic DDL**: `CREATE TABLE`, `ALTER TABLE`, `DROP TABLE`
- **Basic DML**: `INSERT`, `UPDATE`, `DELETE`, `SELECT`
- **Joins**: `INNER JOIN`, `LEFT JOIN`, `RIGHT JOIN`, `CROSS JOIN`
- **Subqueries**: Correlated and non-correlated
- **Aggregations**: `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `GROUP BY`, `HAVING`
- **Basic Window Functions**: `ROW_NUMBER()`, `RANK()`, `DENSE_RANK()`, `LEAD()`, `LAG()`, `FIRST_VALUE()`, `LAST_VALUE()`
- **CTEs**: `WITH` clauses (recursive and non-recursive)
- **Set Operations**: `UNION`, `UNION ALL`, `INTERSECT`, `EXCEPT`
- **Constraints**: `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `NOT NULL`, `CHECK`
- **Indexes**: B-tree indexes (`CREATE INDEX`)
- **Transactions**: `BEGIN`, `COMMIT`, `ROLLBACK`, savepoints
- **JPA/Hibernate**: All standard ORM features

---

## Enforcement Checklist

Before using any PostgreSQL feature, verify:

- [ ] Feature is listed in **"Safe to Use"** section above
- [ ] If not listed, check if equivalent exists in H2
- [ ] If no H2 equivalent, **do not use** - escalate to architecture review
- [ ] Native SQL queries must be tested on both H2 and PostgreSQL
- [ ] Flyway migrations must be compatible with both dialects (use separate scripts if needed)

---

## Testing Strategy

<!--prettier-ignore-->
| Test Type                                        | Database      | Purpose              |
| ------------------------------------------------ | ------------- | -------------------- |
| Unit / Slice (`@DataJpaTest`, `@WebMvcTest`)     | H2            | Fast feedback, CI/CD |
| Integration (`@SpringBootTest` + Testcontainers) | PostgreSQL 15 | Production parity    |
| Manual / Staging                                 | PostgreSQL 15 | Full validation      |

**Rule**: All integration tests MUST pass on PostgreSQL via Testcontainers before merge.

---

## Migration Path

If a PostgreSQL-specific feature becomes necessary:

1. **Create ADR** (Architecture Decision Record) documenting the need
2. **Implement abstraction layer** in Spring service/repository
3. **Provide H2-compatible fallback** for development/testing
4. **Update this document** with the exception
5. **Add integration test** verifying PostgreSQL behavior

---

## References

- [H2 PostgreSQL Compatibility Mode](https://h2database.com/html/features.html#compatibility_modes)
- [H2 Data Types](https://h2database.com/html/datatypes.html)
- [PostgreSQL Data Types](https://www.postgresql.org/docs/current/datatype.html)
- [Spring Boot Testcontainers](https://spring.io/guides/gs/testing-web/)
