#include "runtime.h"

static bool g_runtime_initialized = false;

static double gran_as_num(GranValue v) {
    if (v.type == GRAN_VAL_NUMBER) return v.as.number;
    if (v.type == GRAN_VAL_BOOL) return v.as.boolean ? 1.0 : 0.0;
    return 0.0;
}

void gran_runtime_init(void) {
    if (!g_runtime_initialized) {
        srand((unsigned int)time(NULL));
        g_runtime_initialized = true;
    }
}

GranValue gran_val_null(void) {
    GranValue v;
    v.type = GRAN_VAL_NULL;
    v.as.entity = NULL;
    return v;
}

GranValue gran_val_bool(bool b) {
    GranValue v;
    v.type = GRAN_VAL_BOOL;
    v.as.boolean = b;
    return v;
}

GranValue gran_val_number(double n) {
    GranValue v;
    v.type = GRAN_VAL_NUMBER;
    v.as.number = n;
    return v;
}

GranValue gran_val_string(const char* s) {
    GranValue v;
    v.type = GRAN_VAL_STRING;
    v.as.string = s ? strdup(s) : strdup("");
    return v;
}

GranValue gran_val_list(size_t count, ...) {
    GranList* list = (GranList*)malloc(sizeof(GranList));
    list->capacity = count > 4 ? count : 4;
    list->length = count;
    list->items = (GranValue*)malloc(sizeof(GranValue) * list->capacity);

    va_list args;
    va_start(args, count);
    for (size_t i = 0; i < count; i++) {
        list->items[i] = va_arg(args, GranValue);
    }
    va_end(args);

    GranValue v;
    v.type = GRAN_VAL_LIST;
    v.as.list = list;
    return v;
}

GranValue gran_val_entity(const char* type_name) {
    GranEntity* e = (GranEntity*)malloc(sizeof(GranEntity));
    e->type_name = strdup(type_name ? type_name : "Entity");
    e->capacity = 8;
    e->count = 0;
    e->keys = (char**)malloc(sizeof(char*) * e->capacity);
    e->values = (GranValue*)malloc(sizeof(GranValue) * e->capacity);

    GranValue v;
    v.type = GRAN_VAL_ENTITY;
    v.as.entity = e;
    return v;
}

GranValue gran_entity_get(GranValue entity_val, const char* field) {
    if (entity_val.type == GRAN_VAL_MAP) {
        GranMap* m = entity_val.as.map;
        for (size_t i = 0; i < m->count; i++) {
            if (strcmp(m->keys[i], field) == 0) {
                return m->values[i];
            }
        }
        return gran_val_null();
    }
    if (entity_val.type != GRAN_VAL_ENTITY) return gran_val_null();
    GranEntity* e = entity_val.as.entity;
    for (size_t i = 0; i < e->count; i++) {
        if (strcmp(e->keys[i], field) == 0) {
            return e->values[i];
        }
    }
    return gran_val_null();
}

GranValue gran_entity_set(GranValue entity_val, const char* field, GranValue val) {
    if (entity_val.type == GRAN_VAL_MAP) {
        GranMap* m = entity_val.as.map;
        for (size_t i = 0; i < m->count; i++) {
            if (strcmp(m->keys[i], field) == 0) {
                m->values[i] = val;
                return val;
            }
        }
        if (m->count >= m->capacity) {
            m->capacity = m->capacity == 0 ? 4 : m->capacity * 2;
            m->keys = (char**)realloc(m->keys, sizeof(char*) * m->capacity);
            m->values = (GranValue*)realloc(m->values, sizeof(GranValue) * m->capacity);
        }
        m->keys[m->count] = strdup(field);
        m->values[m->count] = val;
        m->count++;
        return val;
    }
    if (entity_val.type != GRAN_VAL_ENTITY) return gran_val_null();
    GranEntity* e = entity_val.as.entity;
    for (size_t i = 0; i < e->count; i++) {
        if (strcmp(e->keys[i], field) == 0) {
            e->values[i] = val;
            return val;
        }
    }
    if (e->count >= e->capacity) {
        e->capacity *= 2;
        e->keys = (char**)realloc(e->keys, sizeof(char*) * e->capacity);
        e->values = (GranValue*)realloc(e->values, sizeof(GranValue) * e->capacity);
    }
    e->keys[e->count] = strdup(field);
    e->values[e->count] = val;
    e->count++;
    return val;
}

char* gran_to_string(GranValue val) {
    char buf[128];
    switch (val.type) {
        case GRAN_VAL_NULL:
            return strdup("null");
        case GRAN_VAL_BOOL:
            return strdup(val.as.boolean ? "true" : "false");
        case GRAN_VAL_NUMBER: {
            if (!isnan(val.as.number) && !isinf(val.as.number) &&
                val.as.number >= -9007199254740992.0 && val.as.number <= 9007199254740992.0 &&
                val.as.number == floor(val.as.number)) {
                snprintf(buf, sizeof(buf), "%lld", (long long)val.as.number);
            } else {
                snprintf(buf, sizeof(buf), "%g", val.as.number);
            }
            return strdup(buf);
        }
        case GRAN_VAL_STRING:
            return strdup(val.as.string);
        case GRAN_VAL_LIST: {
            GranList* list = val.as.list;
            size_t total_len = 3;
            char** item_strs = (char**)malloc(sizeof(char*) * (list->length > 0 ? list->length : 1));
            for (size_t i = 0; i < list->length; i++) {
                item_strs[i] = gran_to_string(list->items[i]);
                total_len += strlen(item_strs[i]) + 2;
            }
            char* out = (char*)malloc(total_len);
            char* p = out;
            *p++ = '[';
            for (size_t i = 0; i < list->length; i++) {
                size_t slen = strlen(item_strs[i]);
                memcpy(p, item_strs[i], slen);
                p += slen;
                if (i + 1 < list->length) { *p++ = ','; *p++ = ' '; }
                free(item_strs[i]);
            }
            *p++ = ']';
            *p = '\0';
            free(item_strs);
            return out;
        }
        case GRAN_VAL_ENTITY: {
            GranEntity* e = val.as.entity;
            size_t total_len = strlen(e->type_name) + 4;
            char** kv_strs = (char**)malloc(sizeof(char*) * (e->count > 0 ? e->count : 1));
            for (size_t i = 0; i < e->count; i++) {
                char* vstr = gran_to_string(e->values[i]);
                size_t klen = strlen(e->keys[i]) + strlen(vstr) + 6;
                kv_strs[i] = (char*)malloc(klen);
                snprintf(kv_strs[i], klen, "%s: %s", e->keys[i], vstr);
                free(vstr);
                total_len += strlen(kv_strs[i]) + 2;
            }
            char* out = (char*)malloc(total_len);
            char* p = out;
            size_t tlen = strlen(e->type_name);
            memcpy(p, e->type_name, tlen);
            p += tlen;
            *p++ = '{';
            for (size_t i = 0; i < e->count; i++) {
                size_t slen = strlen(kv_strs[i]);
                memcpy(p, kv_strs[i], slen);
                p += slen;
                if (i + 1 < e->count) { *p++ = ','; *p++ = ' '; }
                free(kv_strs[i]);
            }
            *p++ = '}';
            *p = '\0';
            free(kv_strs);
            return out;
        }
        case GRAN_VAL_MAP: {
            GranMap* m = val.as.map;
            size_t total_len = 4;
            char** kv_strs = (char**)malloc(sizeof(char*) * (m->count > 0 ? m->count : 1));
            for (size_t i = 0; i < m->count; i++) {
                char* vstr = gran_to_string(m->values[i]);
                size_t klen = strlen(m->keys[i]) + strlen(vstr) + 6;
                kv_strs[i] = (char*)malloc(klen);
                snprintf(kv_strs[i], klen, "%s: %s", m->keys[i], vstr);
                free(vstr);
                total_len += strlen(kv_strs[i]) + 2;
            }
            char* out = (char*)malloc(total_len);
            char* p = out;
            *p++ = '{';
            for (size_t i = 0; i < m->count; i++) {
                size_t slen = strlen(kv_strs[i]);
                memcpy(p, kv_strs[i], slen);
                p += slen;
                if (i + 1 < m->count) { *p++ = ','; *p++ = ' '; }
                free(kv_strs[i]);
            }
            *p++ = '}';
            *p = '\0';
            free(kv_strs);
            return out;
        }
        default:
            return strdup("<inconnu>");
    }
}

GranValue gran_add(GranValue a, GranValue b) {
    if (a.type == GRAN_VAL_STRING || b.type == GRAN_VAL_STRING) {
        char* sa = gran_to_string(a);
        char* sb = gran_to_string(b);
        size_t len = strlen(sa) + strlen(sb) + 1;
        char* res = (char*)malloc(len);
        strcpy(res, sa);
        strcat(res, sb);
        free(sa);
        free(sb);
        GranValue v;
        v.type = GRAN_VAL_STRING;
        v.as.string = res;
        return v;
    }
    if (a.type == GRAN_VAL_NUMBER && b.type == GRAN_VAL_NUMBER) {
        return gran_val_number(a.as.number + b.as.number);
    }
    return gran_val_null();
}

GranValue gran_sub(GranValue a, GranValue b) {
    if (a.type == GRAN_VAL_NUMBER && b.type == GRAN_VAL_NUMBER) {
        return gran_val_number(a.as.number - b.as.number);
    }
    return gran_val_null();
}

GranValue gran_mul(GranValue a, GranValue b) {
    if (a.type == GRAN_VAL_NUMBER && b.type == GRAN_VAL_NUMBER) {
        return gran_val_number(a.as.number * b.as.number);
    }
    return gran_val_null();
}

GranValue gran_div(GranValue a, GranValue b) {
    if (a.type == GRAN_VAL_NUMBER && b.type == GRAN_VAL_NUMBER) {
        if (b.as.number == 0) return gran_val_number(0);
        return gran_val_number(a.as.number / b.as.number);
    }
    return gran_val_null();
}

GranValue gran_mod(GranValue a, GranValue b) {
    if (a.type == GRAN_VAL_NUMBER && b.type == GRAN_VAL_NUMBER) {
        long long ai = (long long)a.as.number;
        long long bi = (long long)b.as.number;
        if (bi == 0 || (ai == LLONG_MIN && bi == -1)) return gran_val_number(0);
        return gran_val_number((double)(ai % bi));
    }
    return gran_val_null();
}

GranValue gran_neg(GranValue a) {
    if (a.type == GRAN_VAL_NUMBER) {
        return gran_val_number(-a.as.number);
    }
    return gran_val_null();
}

GranValue gran_not(GranValue a) {
    return gran_val_bool(!gran_is_truthy(a));
}

bool gran_is_truthy(GranValue a) {
    switch (a.type) {
        case GRAN_VAL_NULL: return false;
        case GRAN_VAL_BOOL: return a.as.boolean;
        case GRAN_VAL_NUMBER: return a.as.number != 0.0;
        case GRAN_VAL_STRING: return strlen(a.as.string) > 0;
        case GRAN_VAL_LIST: return a.as.list->length > 0;
        case GRAN_VAL_MAP: return a.as.map->count > 0;
        case GRAN_VAL_ENTITY: return true;
        default: return true;
    }
}

GranValue gran_eq(GranValue a, GranValue b) {
    if (a.type != b.type) return gran_val_bool(false);
    switch (a.type) {
        case GRAN_VAL_NULL: return gran_val_bool(true);
        case GRAN_VAL_BOOL: return gran_val_bool(a.as.boolean == b.as.boolean);
        case GRAN_VAL_NUMBER: return gran_val_bool(a.as.number == b.as.number);
        case GRAN_VAL_STRING: return gran_val_bool(strcmp(a.as.string, b.as.string) == 0);
        case GRAN_VAL_LIST: return gran_val_bool(a.as.list == b.as.list);
        case GRAN_VAL_MAP: return gran_val_bool(a.as.map == b.as.map);
        case GRAN_VAL_ENTITY: return gran_val_bool(a.as.entity == b.as.entity);
        default: return gran_val_bool(false);
    }
}

GranValue gran_neq(GranValue a, GranValue b) {
    GranValue eq = gran_eq(a, b);
    return gran_val_bool(!eq.as.boolean);
}

GranValue gran_lt(GranValue a, GranValue b) {
    if (a.type == GRAN_VAL_NUMBER && b.type == GRAN_VAL_NUMBER) {
        return gran_val_bool(a.as.number < b.as.number);
    }
    if (a.type == GRAN_VAL_STRING && b.type == GRAN_VAL_STRING) {
        return gran_val_bool(strcmp(a.as.string, b.as.string) < 0);
    }
    return gran_val_bool(false);
}

GranValue gran_lte(GranValue a, GranValue b) {
    if (a.type == GRAN_VAL_NUMBER && b.type == GRAN_VAL_NUMBER) {
        return gran_val_bool(a.as.number <= b.as.number);
    }
    if (a.type == GRAN_VAL_STRING && b.type == GRAN_VAL_STRING) {
        return gran_val_bool(strcmp(a.as.string, b.as.string) <= 0);
    }
    return gran_val_bool(false);
}

GranValue gran_gt(GranValue a, GranValue b) {
    if (a.type == GRAN_VAL_NUMBER && b.type == GRAN_VAL_NUMBER) {
        return gran_val_bool(a.as.number > b.as.number);
    }
    if (a.type == GRAN_VAL_STRING && b.type == GRAN_VAL_STRING) {
        return gran_val_bool(strcmp(a.as.string, b.as.string) > 0);
    }
    return gran_val_bool(false);
}

GranValue gran_gte(GranValue a, GranValue b) {
    if (a.type == GRAN_VAL_NUMBER && b.type == GRAN_VAL_NUMBER) {
        return gran_val_bool(a.as.number >= b.as.number);
    }
    if (a.type == GRAN_VAL_STRING && b.type == GRAN_VAL_STRING) {
        return gran_val_bool(strcmp(a.as.string, b.as.string) >= 0);
    }
    return gran_val_bool(false);
}

void gran_print(int count, ...) {
    va_list args;
    va_start(args, count);
    for (int i = 0; i < count; i++) {
        GranValue v = va_arg(args, GranValue);
        char* s = gran_to_string(v);
        printf("%s", s);
        free(s);
        if (i + 1 < count) printf(" ");
    }
    va_end(args);
    printf("\n");
}

// --- STREAMS ---

GranValue gran_list_filter(GranValue list_val, GranValue (*predicate)(GranValue)) {
    if (list_val.type != GRAN_VAL_LIST) return list_val;
    GranList* src = list_val.as.list;
    GranList* dest = (GranList*)malloc(sizeof(GranList));
    dest->capacity = src->length > 0 ? src->length : 4;
    dest->length = 0;
    dest->items = (GranValue*)malloc(sizeof(GranValue) * dest->capacity);

    for (size_t i = 0; i < src->length; i++) {
        GranValue res = predicate(src->items[i]);
        if (gran_is_truthy(res)) {
            dest->items[dest->length++] = src->items[i];
        }
    }
    GranValue v;
    v.type = GRAN_VAL_LIST;
    v.as.list = dest;
    return v;
}

GranValue gran_list_map(GranValue list_val, GranValue (*transform)(GranValue)) {
    if (list_val.type != GRAN_VAL_LIST) return list_val;
    GranList* src = list_val.as.list;
    GranList* dest = (GranList*)malloc(sizeof(GranList));
    dest->capacity = src->length > 0 ? src->length : 4;
    dest->length = src->length;
    dest->items = (GranValue*)malloc(sizeof(GranValue) * dest->capacity);

    for (size_t i = 0; i < src->length; i++) {
        dest->items[i] = transform(src->items[i]);
    }
    GranValue v;
    v.type = GRAN_VAL_LIST;
    v.as.list = dest;
    return v;
}

GranValue gran_list_for_each(GranValue list_val, void (*action)(GranValue)) {
    if (list_val.type != GRAN_VAL_LIST) return list_val;
    GranList* src = list_val.as.list;
    for (size_t i = 0; i < src->length; i++) {
        action(src->items[i]);
    }
    return list_val;
}

GranValue gran_list_reduce(GranValue list_val, GranValue (*reducer)(GranValue, GranValue), GranValue initial) {
    if (list_val.type != GRAN_VAL_LIST) return initial;
    GranList* src = list_val.as.list;
    GranValue acc = initial;
    for (size_t i = 0; i < src->length; i++) {
        acc = reducer(acc, src->items[i]);
    }
    return acc;
}

GranValue gran_list_find(GranValue list_val, GranValue (*predicate)(GranValue)) {
    if (list_val.type != GRAN_VAL_LIST) return gran_val_null();
    GranList* src = list_val.as.list;
    for (size_t i = 0; i < src->length; i++) {
        if (gran_is_truthy(predicate(src->items[i]))) {
            return src->items[i];
        }
    }
    return gran_val_null();
}

GranValue gran_list_any(GranValue list_val, GranValue (*predicate)(GranValue)) {
    if (list_val.type != GRAN_VAL_LIST) return gran_val_bool(false);
    GranList* src = list_val.as.list;
    for (size_t i = 0; i < src->length; i++) {
        if (gran_is_truthy(predicate(src->items[i]))) {
            return gran_val_bool(true);
        }
    }
    return gran_val_bool(false);
}

GranValue gran_list_all(GranValue list_val, GranValue (*predicate)(GranValue)) {
    if (list_val.type != GRAN_VAL_LIST) return gran_val_bool(false);
    GranList* src = list_val.as.list;
    for (size_t i = 0; i < src->length; i++) {
        if (!gran_is_truthy(predicate(src->items[i]))) {
            return gran_val_bool(false);
        }
    }
    return gran_val_bool(true);
}

GranValue gran_list_count(GranValue list_val) {
    if (list_val.type != GRAN_VAL_LIST) return gran_val_number(0);
    return gran_val_number((double)list_val.as.list->length);
}

// --- MANIPULATION DIRECTE ET MÉTHODES DE LISTE ---

GranValue gran_list_get(GranValue list_val, GranValue index_val) {
    if (list_val.type == GRAN_VAL_MAP) return gran_map_get(list_val, index_val);
    if (list_val.type == GRAN_VAL_STRING) {
        char* str = list_val.as.string;
        long long len = (long long)strlen(str);
        long long idx = (long long)gran_as_num(index_val);
        if (idx < 0) idx += len;
        if (idx < 0 || idx >= len) return gran_val_null();
        char buf[2] = { str[idx], '\0' };
        return gran_val_string(buf);
    }
    if (list_val.type != GRAN_VAL_LIST) return gran_val_null();
    GranList* list = list_val.as.list;
    long long idx = (long long)gran_as_num(index_val);
    if (idx < 0) idx += list->length;
    if (idx < 0 || (size_t)idx >= list->length) return gran_val_null();
    return list->items[idx];
}

GranValue gran_list_set(GranValue list_val, GranValue index_val, GranValue val) {
    if (list_val.type == GRAN_VAL_MAP) return gran_map_set(list_val, index_val, val);
    if (list_val.type != GRAN_VAL_LIST) return gran_val_null();
    GranList* list = list_val.as.list;
    long long idx = (long long)gran_as_num(index_val);
    if (idx < 0) idx += list->length;
    if (idx < 0 || (size_t)idx >= list->length) return gran_val_null();
    list->items[idx] = val;
    return val;
}

GranValue gran_list_add(GranValue list_val, GranValue item) {
    if (list_val.type != GRAN_VAL_LIST) return list_val;
    GranList* list = list_val.as.list;
    if (list->length >= list->capacity) {
        list->capacity = list->capacity < 4 ? 4 : list->capacity * 2;
        list->items = (GranValue*)realloc(list->items, sizeof(GranValue) * list->capacity);
    }
    list->items[list->length++] = item;
    return list_val;
}

GranValue gran_list_first(GranValue list_val) {
    if (list_val.type != GRAN_VAL_LIST) return gran_val_null();
    GranList* list = list_val.as.list;
    if (list->length == 0) return gran_val_null();
    return list->items[0];
}

GranValue gran_list_last(GranValue list_val) {
    if (list_val.type != GRAN_VAL_LIST) return gran_val_null();
    GranList* list = list_val.as.list;
    if (list->length == 0) return gran_val_null();
    return list->items[list->length - 1];
}

GranValue gran_list_length(GranValue list_val) {
    if (list_val.type == GRAN_VAL_MAP) return gran_map_length(list_val);
    if (list_val.type == GRAN_VAL_STRING) return gran_val_number((double)strlen(list_val.as.string));
    if (list_val.type != GRAN_VAL_LIST) return gran_val_number(0);
    return gran_val_number((double)list_val.as.list->length);
}

GranValue gran_list_remove(GranValue list_val, GranValue index_val) {
    if (list_val.type == GRAN_VAL_MAP) return gran_map_remove(list_val, index_val);
    if (list_val.type != GRAN_VAL_LIST || index_val.type != GRAN_VAL_NUMBER) return gran_val_null();
    GranList* list = list_val.as.list;
    long long idx = (long long)index_val.as.number;
    if (idx < 0) idx += (long long)list->length;
    if (idx < 0 || (size_t)idx >= list->length) return gran_val_null();
    GranValue removed = list->items[idx];
    for (size_t i = (size_t)idx; i + 1 < list->length; i++) {
        list->items[i] = list->items[i + 1];
    }
    list->length--;
    return removed;
}

GranValue gran_list_insert(GranValue list_val, GranValue index_val, GranValue elem) {
    if (list_val.type != GRAN_VAL_LIST || index_val.type != GRAN_VAL_NUMBER) return list_val;
    GranList* list = list_val.as.list;
    long long idx = (long long)index_val.as.number;
    if (idx < 0) idx = 0;
    if ((size_t)idx > list->length) idx = list->length;

    if (list->length >= list->capacity) {
        list->capacity = list->capacity < 4 ? 4 : list->capacity * 2;
        list->items = (GranValue*)realloc(list->items, sizeof(GranValue) * list->capacity);
    }
    for (size_t i = list->length; i > (size_t)idx; i--) {
        list->items[i] = list->items[i - 1];
    }
    list->items[idx] = elem;
    list->length++;
    return list_val;
}

GranValue gran_list_slice(GranValue list_val, GranValue start_val, GranValue end_val) {
    if (list_val.type == GRAN_VAL_STRING) {
        return gran_string_substring(list_val, start_val, end_val);
    }
    if (list_val.type != GRAN_VAL_LIST) return gran_val_list(0);
    GranList* list = list_val.as.list;
    long long start = 0;
    long long end = (long long)list->length;

    if (start_val.type == GRAN_VAL_NUMBER) {
        start = (long long)start_val.as.number;
        if (start < 0) start += list->length;
        if (start < 0) start = 0;
        if ((size_t)start > list->length) start = list->length;
    }
    if (end_val.type == GRAN_VAL_NUMBER) {
        end = (long long)end_val.as.number;
        if (end < 0) end += list->length;
        if (end < 0) end = 0;
        if ((size_t)end > list->length) end = list->length;
    }
    if (end < start) end = start;

    size_t new_len = (size_t)(end - start);
    GranList* dest = (GranList*)malloc(sizeof(GranList));
    dest->capacity = new_len > 0 ? new_len : 4;
    dest->length = new_len;
    dest->items = (GranValue*)malloc(sizeof(GranValue) * dest->capacity);
    for (size_t i = 0; i < new_len; i++) {
        dest->items[i] = list->items[start + i];
    }
    GranValue v;
    v.type = GRAN_VAL_LIST;
    v.as.list = dest;
    return v;
}

// --- DICTIONNAIRES / MAPS ---

GranValue gran_val_map(size_t count, ...) {
    GranMap* m = (GranMap*)malloc(sizeof(GranMap));
    m->capacity = count > 4 ? count : 4;
    m->count = count;
    m->keys = (char**)malloc(sizeof(char*) * m->capacity);
    m->values = (GranValue*)malloc(sizeof(GranValue) * m->capacity);

    va_list ap;
    va_start(ap, count);
    for (size_t i = 0; i < count; i++) {
        m->keys[i] = strdup(va_arg(ap, const char*));
        m->values[i] = va_arg(ap, GranValue);
    }
    va_end(ap);

    GranValue v;
    v.type = GRAN_VAL_MAP;
    v.as.map = m;
    return v;
}

GranValue gran_val_map_kv(size_t count, ...) {
    GranMap* m = (GranMap*)malloc(sizeof(GranMap));
    m->capacity = count > 4 ? count : 4;
    m->count = count;
    m->keys = (char**)malloc(sizeof(char*) * m->capacity);
    m->values = (GranValue*)malloc(sizeof(GranValue) * m->capacity);

    va_list ap;
    va_start(ap, count);
    for (size_t i = 0; i < count; i++) {
        GranValue k = va_arg(ap, GranValue);
        GranValue val = va_arg(ap, GranValue);
        m->keys[i] = gran_to_string(k);
        m->values[i] = val;
    }
    va_end(ap);

    GranValue v;
    v.type = GRAN_VAL_MAP;
    v.as.map = m;
    return v;
}

GranValue gran_contains(GranValue obj_val, GranValue item_val) {
    if (obj_val.type == GRAN_VAL_MAP) return gran_map_has(obj_val, item_val);
    if (obj_val.type == GRAN_VAL_STRING) return gran_string_contains(obj_val, item_val);
    if (obj_val.type == GRAN_VAL_LIST) {
        GranList* l = obj_val.as.list;
        for (size_t i = 0; i < l->length; i++) {
            if (gran_eq(l->items[i], item_val).as.boolean) return gran_val_bool(true);
        }
    }
    return gran_val_bool(false);
}

GranValue gran_map_get(GranValue map_val, GranValue key_val) {
    if (map_val.type != GRAN_VAL_MAP) return gran_val_null();
    GranMap* m = map_val.as.map;
    char* key = gran_to_string(key_val);
    for (size_t i = 0; i < m->count; i++) {
        if (strcmp(m->keys[i], key) == 0) {
            free(key);
            return m->values[i];
        }
    }
    free(key);
    return gran_val_null();
}

GranValue gran_map_set(GranValue map_val, GranValue key_val, GranValue val) {
    if (map_val.type != GRAN_VAL_MAP) return gran_val_null();
    GranMap* m = map_val.as.map;
    char* key = gran_to_string(key_val);
    for (size_t i = 0; i < m->count; i++) {
        if (strcmp(m->keys[i], key) == 0) {
            m->values[i] = val;
            free(key);
            return val;
        }
    }
    if (m->count >= m->capacity) {
        m->capacity = m->capacity < 4 ? 4 : m->capacity * 2;
        m->keys = (char**)realloc(m->keys, sizeof(char*) * m->capacity);
        m->values = (GranValue*)realloc(m->values, sizeof(GranValue) * m->capacity);
    }
    m->keys[m->count] = key;
    m->values[m->count] = val;
    m->count++;
    return val;
}

GranValue gran_map_has(GranValue map_val, GranValue key_val) {
    if (map_val.type != GRAN_VAL_MAP) return gran_val_bool(false);
    GranMap* m = map_val.as.map;
    char* key = gran_to_string(key_val);
    for (size_t i = 0; i < m->count; i++) {
        if (strcmp(m->keys[i], key) == 0) {
            free(key);
            return gran_val_bool(true);
        }
    }
    free(key);
    return gran_val_bool(false);
}

GranValue gran_map_remove(GranValue map_val, GranValue key_val) {
    if (map_val.type != GRAN_VAL_MAP) return gran_val_null();
    GranMap* m = map_val.as.map;
    char* key = gran_to_string(key_val);
    for (size_t i = 0; i < m->count; i++) {
        if (strcmp(m->keys[i], key) == 0) {
            free(m->keys[i]);
            GranValue removed = m->values[i];
            for (size_t j = i; j + 1 < m->count; j++) {
                m->keys[j] = m->keys[j + 1];
                m->values[j] = m->values[j + 1];
            }
            m->count--;
            free(key);
            return removed;
        }
    }
    free(key);
    return gran_val_null();
}

GranValue gran_map_keys(GranValue map_val) {
    if (map_val.type != GRAN_VAL_MAP) return gran_val_list(0);
    GranMap* m = map_val.as.map;
    GranList* list = (GranList*)malloc(sizeof(GranList));
    list->capacity = m->count > 0 ? m->count : 4;
    list->length = m->count;
    list->items = (GranValue*)malloc(sizeof(GranValue) * list->capacity);
    for (size_t i = 0; i < m->count; i++) {
        list->items[i] = gran_val_string(m->keys[i]);
    }
    GranValue v;
    v.type = GRAN_VAL_LIST;
    v.as.list = list;
    return v;
}

GranValue gran_map_values(GranValue map_val) {
    if (map_val.type != GRAN_VAL_MAP) return gran_val_list(0);
    GranMap* m = map_val.as.map;
    GranList* list = (GranList*)malloc(sizeof(GranList));
    list->capacity = m->count > 0 ? m->count : 4;
    list->length = m->count;
    list->items = (GranValue*)malloc(sizeof(GranValue) * list->capacity);
    for (size_t i = 0; i < m->count; i++) {
        list->items[i] = m->values[i];
    }
    GranValue v;
    v.type = GRAN_VAL_LIST;
    v.as.list = list;
    return v;
}

GranValue gran_map_length(GranValue map_val) {
    if (map_val.type != GRAN_VAL_MAP) return gran_val_number(0);
    return gran_val_number((double)map_val.as.map->count);
}

// --- BUS D'ÉVÉNEMENTS ---

typedef struct GranEventListener {
    char* type_name;
    char* event_name;
    GranEventHandler handler;
    struct GranEventListener* next;
} GranEventListener;

static GranEventListener* g_event_listeners = NULL;

void gran_event_on(const char* type_name, const char* event_name, GranEventHandler handler) {
    GranEventListener* l = (GranEventListener*)malloc(sizeof(GranEventListener));
    l->type_name = strdup(type_name);
    l->event_name = strdup(event_name);
    l->handler = handler;
    l->next = g_event_listeners;
    g_event_listeners = l;
}

void gran_event_emit(GranValue instance, const char* event_name, int arg_count, ...) {
    if (instance.type != GRAN_VAL_ENTITY) return;
    GranEntity* e = instance.as.entity;
    GranValue* args = NULL;
    if (arg_count > 0) {
        args = (GranValue*)malloc(sizeof(GranValue) * arg_count);
        va_list ap;
        va_start(ap, arg_count);
        for (int i = 0; i < arg_count; i++) {
            args[i] = va_arg(ap, GranValue);
        }
        va_end(ap);
    }

    GranEventListener* cur = g_event_listeners;
    while (cur) {
        if (strcmp(cur->type_name, e->type_name) == 0 && strcmp(cur->event_name, event_name) == 0) {
            cur->handler(instance, arg_count, args);
        }
        cur = cur->next;
    }

    if (args) free(args);
}

// --- GAME TOOLKIT ---

GranValue gran_random(GranValue min_val, GranValue max_val) {
    gran_runtime_init();
    long long min_n = (long long)gran_as_num(min_val);
    long long max_n = (long long)gran_as_num(max_val);
    if (max_n < min_n) {
        long long tmp = min_n;
        min_n = max_n;
        max_n = tmp;
    }
    uint64_t range = (uint64_t)(max_n - min_n) + 1ULL;
    uint64_t r = ((uint64_t)(unsigned int)rand() << 30) ^ ((uint64_t)(unsigned int)rand() << 15) ^ (uint64_t)(unsigned int)rand();
    long long val = min_n + (range > 0 ? (long long)(r % range) : 0);
    return gran_val_number((double)val);
}

GranValue gran_sleep(GranValue ms_val) {
#ifdef _WIN32
    Sleep((DWORD)gran_as_num(ms_val));
#endif
    return gran_val_null();
}

GranValue gran_input(GranValue prompt_val) {
    char* p = gran_to_string(prompt_val);
    printf("%s", p);
    fflush(stdout);
    free(p);

    char buf[512];
    if (fgets(buf, sizeof(buf), stdin)) {
        size_t len = strlen(buf);
        if (len > 0 && buf[len - 1] == '\n') buf[--len] = '\0';
        if (len > 0 && buf[len - 1] == '\r') buf[--len] = '\0';
        return gran_val_string(buf);
    }
    return gran_val_string("");
}

// --- GESTION DES EXCEPTIONS (TRY / CATCH / THROW) ---

GranTryContext* g_gran_try_stack = NULL;

void gran_throw(GranValue error_val) {
    if (g_gran_try_stack != NULL) {
        g_gran_try_stack->error_val = error_val;
        longjmp(g_gran_try_stack->jmp, 1);
    } else {
        char* err_str = gran_to_string(error_val);
        fprintf(stderr, "Erreur fatale non capturee : %s\n", err_str);
        free(err_str);
        exit(1);
    }
}

// --- MOTEUR GRAPHIQUE 2D & GAME LOOP (WIN32 GDI) ---

#ifdef _WIN32
static HWND g_gran_hwnd = NULL;
static HDC g_gran_hdc_window = NULL;
static HDC g_gran_hdc_mem = NULL;
static HBITMAP g_gran_hbm_mem = NULL;
static HBITMAP g_gran_hbm_old = NULL;
static int g_gran_win_width = 800;
static int g_gran_win_height = 600;
static bool g_gran_window_running = false;

static bool g_key_down[256] = {0};
static bool g_key_pressed[256] = {0};
static int g_mouse_x = 0;
static int g_mouse_y = 0;
static bool g_mouse_down[3] = {0};
static bool g_mouse_pressed[3] = {0};

static LARGE_INTEGER g_timer_freq;
static LARGE_INTEGER g_timer_last;
static double g_delta_time = 0.016;
static double g_fps = 60.0;
static double g_fps_timer = 0.0;
static int g_frame_counter = 0;
static int g_target_fps = 60;

static LRESULT CALLBACK GranWndProc(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam) {
    switch (msg) {
        case WM_CLOSE:
            g_gran_window_running = false;
            DestroyWindow(hwnd);
            return 0;
        case WM_DESTROY:
            g_gran_window_running = false;
            PostQuitMessage(0);
            return 0;
        case WM_KEYDOWN:
            if (wParam < 256) {
                if (!g_key_down[wParam]) g_key_pressed[wParam] = true;
                g_key_down[wParam] = true;
            }
            return 0;
        case WM_KEYUP:
            if (wParam < 256) {
                g_key_down[wParam] = false;
            }
            return 0;
        case WM_MOUSEMOVE:
            g_mouse_x = (short)LOWORD(lParam);
            g_mouse_y = (short)HIWORD(lParam);
            return 0;
        case WM_LBUTTONDOWN:
            if (!g_mouse_down[0]) g_mouse_pressed[0] = true;
            g_mouse_down[0] = true;
            return 0;
        case WM_LBUTTONUP:
            g_mouse_down[0] = false;
            return 0;
        case WM_RBUTTONDOWN:
            if (!g_mouse_down[1]) g_mouse_pressed[1] = true;
            g_mouse_down[1] = true;
            return 0;
        case WM_RBUTTONUP:
            g_mouse_down[1] = false;
            return 0;
        case WM_MBUTTONDOWN:
            if (!g_mouse_down[2]) g_mouse_pressed[2] = true;
            g_mouse_down[2] = true;
            return 0;
        case WM_MBUTTONUP:
            g_mouse_down[2] = false;
            return 0;
        case WM_PAINT: {
            PAINTSTRUCT ps;
            HDC hdc = BeginPaint(hwnd, &ps);
            if (g_gran_hdc_mem) {
                BitBlt(hdc, 0, 0, g_gran_win_width, g_gran_win_height, g_gran_hdc_mem, 0, 0, SRCCOPY);
            }
            EndPaint(hwnd, &ps);
            return 0;
        }
        case WM_ERASEBKGND:
            return 1;
    }
    return DefWindowProcA(hwnd, msg, wParam, lParam);
}

static COLORREF _gran_parse_color(GranValue val) {
    if (val.type == GRAN_VAL_NUMBER) {
        return (COLORREF)(unsigned long)val.as.number;
    }
    if (val.type == GRAN_VAL_STRING && val.as.string) {
        char* s = val.as.string;
        if (_stricmp(s, "RED") == 0 || _stricmp(s, "ROUGE") == 0) return RGB(255, 0, 0);
        if (_stricmp(s, "GREEN") == 0 || _stricmp(s, "VERT") == 0) return RGB(0, 255, 0);
        if (_stricmp(s, "BLUE") == 0 || _stricmp(s, "BLEU") == 0) return RGB(0, 0, 255);
        if (_stricmp(s, "WHITE") == 0 || _stricmp(s, "BLANC") == 0) return RGB(255, 255, 255);
        if (_stricmp(s, "BLACK") == 0 || _stricmp(s, "NOIR") == 0) return RGB(0, 0, 0);
        if (_stricmp(s, "YELLOW") == 0 || _stricmp(s, "JAUNE") == 0) return RGB(255, 255, 0);
        if (_stricmp(s, "ORANGE") == 0) return RGB(255, 165, 0);
        if (_stricmp(s, "PURPLE") == 0 || _stricmp(s, "VIOLET") == 0) return RGB(128, 0, 128);
        if (_stricmp(s, "CYAN") == 0) return RGB(0, 255, 255);
        if (_stricmp(s, "GRAY") == 0 || _stricmp(s, "GREY") == 0 || _stricmp(s, "GRIS") == 0) return RGB(128, 128, 128);
        if (_stricmp(s, "DARKGRAY") == 0 || _stricmp(s, "GRIS_FONCE") == 0) return RGB(40, 40, 40);

        if (s[0] == '#' && strlen(s) == 7) {
            unsigned int r = 0, g = 0, b = 0;
            if (sscanf(s + 1, "%02x%02x%02x", &r, &g, &b) == 3) {
                return RGB(r, g, b);
            }
        }
    }
    return RGB(255, 255, 255);
}

static int _gran_parse_vkey(GranValue key_val) {
    if (key_val.type == GRAN_VAL_NUMBER) {
        return (int)key_val.as.number;
    }
    if (key_val.type != GRAN_VAL_STRING || !key_val.as.string) return 0;
    char* str = key_val.as.string;
    if (!*str) return 0;

    if (strlen(str) == 1) {
        char ch = str[0];
        if (ch >= 'a' && ch <= 'z') return (ch - 'a' + 'A');
        if (ch >= 'A' && ch <= 'Z') return ch;
        if (ch >= '0' && ch <= '9') return ch;
        if (ch == ' ') return VK_SPACE;
    }

    if (_stricmp(str, "SPACE") == 0 || _stricmp(str, "ESPACE") == 0) return VK_SPACE;
    if (_stricmp(str, "UP") == 0 || _stricmp(str, "HAUT") == 0) return VK_UP;
    if (_stricmp(str, "DOWN") == 0 || _stricmp(str, "BAS") == 0) return VK_DOWN;
    if (_stricmp(str, "LEFT") == 0 || _stricmp(str, "GAUCHE") == 0) return VK_LEFT;
    if (_stricmp(str, "RIGHT") == 0 || _stricmp(str, "DROITE") == 0) return VK_RIGHT;
    if (_stricmp(str, "ESCAPE") == 0 || _stricmp(str, "ECHAP") == 0) return VK_ESCAPE;
    if (_stricmp(str, "ENTER") == 0 || _stricmp(str, "ENTREE") == 0) return VK_RETURN;
    if (_stricmp(str, "SHIFT") == 0) return VK_SHIFT;
    if (_stricmp(str, "CONTROL") == 0 || _stricmp(str, "CTRL") == 0) return VK_CONTROL;
    if (_stricmp(str, "TAB") == 0) return VK_TAB;
    if (_stricmp(str, "BACKSPACE") == 0) return VK_BACK;
    return 0;
}
#endif

GranValue gran_window_open(GranValue title_val, GranValue width_val, GranValue height_val) {
#ifdef _WIN32
    if (g_gran_window_running && g_gran_hwnd) {
        return gran_val_bool(true);
    }
    gran_runtime_init();

    char* title = gran_to_string(title_val);
    g_gran_win_width = (int)width_val.as.number;
    g_gran_win_height = (int)height_val.as.number;
    if (g_gran_win_width <= 0) g_gran_win_width = 800;
    if (g_gran_win_height <= 0) g_gran_win_height = 600;

    HINSTANCE hInstance = GetModuleHandle(NULL);
    WNDCLASSA wc = {0};
    wc.lpfnWndProc = GranWndProc;
    wc.hInstance = hInstance;
    wc.lpszClassName = "GranWindowClass";
    wc.hCursor = LoadCursor(NULL, IDC_ARROW);
    wc.hIcon = LoadIcon(NULL, IDI_APPLICATION);
    RegisterClassA(&wc);

    RECT r = {0, 0, g_gran_win_width, g_gran_win_height};
    DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
    AdjustWindowRect(&r, style, FALSE);
    int win_w = r.right - r.left;
    int win_h = r.bottom - r.top;

    int screen_w = GetSystemMetrics(SM_CXSCREEN);
    int screen_h = GetSystemMetrics(SM_CYSCREEN);
    int pos_x = (screen_w - win_w) / 2;
    int pos_y = (screen_h - win_h) / 2;
    if (pos_x < 0) pos_x = 0;
    if (pos_y < 0) pos_y = 0;

    g_gran_hwnd = CreateWindowA(
        "GranWindowClass",
        title,
        style,
        pos_x, pos_y,
        win_w, win_h,
        NULL, NULL, hInstance, NULL
    );
    free(title);

    if (!g_gran_hwnd) {
        return gran_val_bool(false);
    }

    g_gran_hdc_window = GetDC(g_gran_hwnd);
    g_gran_hdc_mem = CreateCompatibleDC(g_gran_hdc_window);
    g_gran_hbm_mem = CreateCompatibleBitmap(g_gran_hdc_window, g_gran_win_width, g_gran_win_height);
    g_gran_hbm_old = (HBITMAP)SelectObject(g_gran_hdc_mem, g_gran_hbm_mem);

    SetBkMode(g_gran_hdc_mem, TRANSPARENT);

    HBRUSH black_br = CreateSolidBrush(RGB(0, 0, 0));
    RECT cr = {0, 0, g_gran_win_width, g_gran_win_height};
    FillRect(g_gran_hdc_mem, &cr, black_br);
    DeleteObject(black_br);

    ShowWindow(g_gran_hwnd, SW_SHOW);
    UpdateWindow(g_gran_hwnd);

    QueryPerformanceFrequency(&g_timer_freq);
    QueryPerformanceCounter(&g_timer_last);
    g_delta_time = 0.0166;
    g_fps = 60.0;
    g_fps_timer = 0.0;
    g_frame_counter = 0;
    g_gran_window_running = true;

    return gran_val_bool(true);
#else
    return gran_val_bool(false);
#endif
}

GranValue gran_window_is_open(void) {
#ifdef _WIN32
    if (!g_gran_window_running || !g_gran_hwnd) {
        return gran_val_bool(false);
    }
    MSG msg;
    while (PeekMessageA(&msg, NULL, 0, 0, PM_REMOVE)) {
        if (msg.message == WM_QUIT) {
            g_gran_window_running = false;
            return gran_val_bool(false);
        }
        TranslateMessage(&msg);
        DispatchMessageA(&msg);
    }
    return gran_val_bool(g_gran_window_running);
#else
    return gran_val_bool(false);
#endif
}

GranValue gran_window_update(void) {
#ifdef _WIN32
    if (!g_gran_window_running || !g_gran_hwnd) {
        return gran_val_null();
    }

    BitBlt(g_gran_hdc_window, 0, 0, g_gran_win_width, g_gran_win_height, g_gran_hdc_mem, 0, 0, SRCCOPY);

    for (int i = 0; i < 256; i++) g_key_pressed[i] = false;
    for (int i = 0; i < 3; i++) g_mouse_pressed[i] = false;

    MSG msg;
    while (PeekMessageA(&msg, NULL, 0, 0, PM_REMOVE)) {
        if (msg.message == WM_QUIT) {
            g_gran_window_running = false;
            return gran_val_null();
        }
        TranslateMessage(&msg);
        DispatchMessageA(&msg);
    }

    LARGE_INTEGER now;
    QueryPerformanceCounter(&now);
    double elapsed = (double)(now.QuadPart - g_timer_last.QuadPart) / (double)g_timer_freq.QuadPart;

    if (g_target_fps > 0) {
        double target_dt = 1.0 / (double)g_target_fps;
        while (elapsed < target_dt) {
            double remain_ms = (target_dt - elapsed) * 1000.0;
            if (remain_ms > 2.0) Sleep(1);
            QueryPerformanceCounter(&now);
            elapsed = (double)(now.QuadPart - g_timer_last.QuadPart) / (double)g_timer_freq.QuadPart;
        }
    }

    g_delta_time = elapsed;
    g_timer_last = now;

    g_frame_counter++;
    g_fps_timer += elapsed;
    if (g_fps_timer >= 0.5) {
        g_fps = (double)g_frame_counter / g_fps_timer;
        g_frame_counter = 0;
        g_fps_timer = 0.0;
    }

    return gran_val_null();
#else
    return gran_val_null();
#endif
}

GranValue gran_window_close(void) {
#ifdef _WIN32
    if (g_gran_hwnd) {
        if (g_gran_hdc_mem && g_gran_hbm_old) {
            SelectObject(g_gran_hdc_mem, g_gran_hbm_old);
        }
        if (g_gran_hbm_mem) DeleteObject(g_gran_hbm_mem);
        if (g_gran_hdc_mem) DeleteDC(g_gran_hdc_mem);
        if (g_gran_hdc_window) ReleaseDC(g_gran_hwnd, g_gran_hdc_window);
        DestroyWindow(g_gran_hwnd);
        g_gran_hwnd = NULL;
        g_gran_hdc_window = NULL;
        g_gran_hdc_mem = NULL;
        g_gran_hbm_mem = NULL;
        g_gran_hbm_old = NULL;
        g_gran_window_running = false;
    }
#endif
    return gran_val_null();
}

GranValue gran_window_title(GranValue title_val) {
#ifdef _WIN32
    if (g_gran_hwnd) {
        char* t = gran_to_string(title_val);
        SetWindowTextA(g_gran_hwnd, t);
        free(t);
    }
#endif
    return gran_val_null();
}

GranValue gran_rgb(GranValue r_val, GranValue g_val, GranValue b_val) {
    int r = (int)r_val.as.number;
    int g = (int)g_val.as.number;
    int b = (int)b_val.as.number;
    if (r < 0) r = 0; else if (r > 255) r = 255;
    if (g < 0) g = 0; else if (g > 255) g = 255;
    if (b < 0) b = 0; else if (b > 255) b = 255;
    return gran_val_number((double)RGB(r, g, b));
}

GranValue gran_rgba(GranValue r_val, GranValue g_val, GranValue b_val, GranValue a_val) {
    (void)a_val;
    return gran_rgb(r_val, g_val, b_val);
}

GranValue gran_draw_clear(GranValue color_val) {
#ifdef _WIN32
    if (!g_gran_hdc_mem) return gran_val_null();
    COLORREF c = _gran_parse_color(color_val);
    HBRUSH b = CreateSolidBrush(c);
    RECT r = {0, 0, g_gran_win_width, g_gran_win_height};
    FillRect(g_gran_hdc_mem, &r, b);
    DeleteObject(b);
#endif
    return gran_val_null();
}

GranValue gran_draw_rect(GranValue x_val, GranValue y_val, GranValue w_val, GranValue h_val, GranValue color_val) {
#ifdef _WIN32
    if (!g_gran_hdc_mem) return gran_val_null();
    COLORREF c = _gran_parse_color(color_val);
    HPEN p = CreatePen(PS_SOLID, 1, c);
    HBRUSH b = (HBRUSH)GetStockObject(NULL_BRUSH);
    HPEN old_p = (HPEN)SelectObject(g_gran_hdc_mem, p);
    HBRUSH old_b = (HBRUSH)SelectObject(g_gran_hdc_mem, b);

    int x = (int)x_val.as.number;
    int y = (int)y_val.as.number;
    int w = (int)w_val.as.number;
    int h = (int)h_val.as.number;
    Rectangle(g_gran_hdc_mem, x, y, x + w, y + h);

    SelectObject(g_gran_hdc_mem, old_p);
    SelectObject(g_gran_hdc_mem, old_b);
    DeleteObject(p);
#endif
    return gran_val_null();
}

GranValue gran_draw_rect_fill(GranValue x_val, GranValue y_val, GranValue w_val, GranValue h_val, GranValue color_val) {
#ifdef _WIN32
    if (!g_gran_hdc_mem) return gran_val_null();
    COLORREF c = _gran_parse_color(color_val);
    HBRUSH b = CreateSolidBrush(c);
    int x = (int)x_val.as.number;
    int y = (int)y_val.as.number;
    int w = (int)w_val.as.number;
    int h = (int)h_val.as.number;
    RECT r = {x, y, x + w, y + h};
    FillRect(g_gran_hdc_mem, &r, b);
    DeleteObject(b);
#endif
    return gran_val_null();
}

GranValue gran_draw_circle(GranValue x_val, GranValue y_val, GranValue r_val, GranValue color_val) {
#ifdef _WIN32
    if (!g_gran_hdc_mem) return gran_val_null();
    COLORREF c = _gran_parse_color(color_val);
    HPEN p = CreatePen(PS_SOLID, 1, c);
    HBRUSH b = (HBRUSH)GetStockObject(NULL_BRUSH);
    HPEN old_p = (HPEN)SelectObject(g_gran_hdc_mem, p);
    HBRUSH old_b = (HBRUSH)SelectObject(g_gran_hdc_mem, b);

    int x = (int)x_val.as.number;
    int y = (int)y_val.as.number;
    int r = (int)r_val.as.number;
    Ellipse(g_gran_hdc_mem, x - r, y - r, x + r, y + r);

    SelectObject(g_gran_hdc_mem, old_p);
    SelectObject(g_gran_hdc_mem, old_b);
    DeleteObject(p);
#endif
    return gran_val_null();
}

GranValue gran_draw_circle_fill(GranValue x_val, GranValue y_val, GranValue r_val, GranValue color_val) {
#ifdef _WIN32
    if (!g_gran_hdc_mem) return gran_val_null();
    COLORREF c = _gran_parse_color(color_val);
    HPEN p = CreatePen(PS_SOLID, 1, c);
    HBRUSH b = CreateSolidBrush(c);
    HPEN old_p = (HPEN)SelectObject(g_gran_hdc_mem, p);
    HBRUSH old_b = (HBRUSH)SelectObject(g_gran_hdc_mem, b);

    int x = (int)x_val.as.number;
    int y = (int)y_val.as.number;
    int r = (int)r_val.as.number;
    Ellipse(g_gran_hdc_mem, x - r, y - r, x + r, y + r);

    SelectObject(g_gran_hdc_mem, old_p);
    SelectObject(g_gran_hdc_mem, old_b);
    DeleteObject(p);
    DeleteObject(b);
#endif
    return gran_val_null();
}

GranValue gran_draw_line(GranValue x1_val, GranValue y1_val, GranValue x2_val, GranValue y2_val, GranValue color_val) {
#ifdef _WIN32
    if (!g_gran_hdc_mem) return gran_val_null();
    COLORREF c = _gran_parse_color(color_val);
    HPEN p = CreatePen(PS_SOLID, 1, c);
    HPEN old_p = (HPEN)SelectObject(g_gran_hdc_mem, p);

    MoveToEx(g_gran_hdc_mem, (int)x1_val.as.number, (int)y1_val.as.number, NULL);
    LineTo(g_gran_hdc_mem, (int)x2_val.as.number, (int)y2_val.as.number);

    SelectObject(g_gran_hdc_mem, old_p);
    DeleteObject(p);
#endif
    return gran_val_null();
}

GranValue gran_draw_pixel(GranValue x_val, GranValue y_val, GranValue color_val) {
#ifdef _WIN32
    if (!g_gran_hdc_mem) return gran_val_null();
    COLORREF c = _gran_parse_color(color_val);
    SetPixel(g_gran_hdc_mem, (int)x_val.as.number, (int)y_val.as.number, c);
#endif
    return gran_val_null();
}

GranValue gran_draw_text(GranValue x_val, GranValue y_val, GranValue text_val, GranValue size_val, GranValue color_val) {
#ifdef _WIN32
    if (!g_gran_hdc_mem) return gran_val_null();
    COLORREF c = _gran_parse_color(color_val);
    SetTextColor(g_gran_hdc_mem, c);

    int font_size = (int)size_val.as.number;
    if (font_size <= 0) font_size = 16;

    HFONT font = CreateFontA(
        font_size, 0, 0, 0, FW_BOLD, FALSE, FALSE, FALSE,
        DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
        CLEARTYPE_QUALITY, DEFAULT_PITCH | FF_DONTCARE, "Arial"
    );
    HFONT old_f = (HFONT)SelectObject(g_gran_hdc_mem, font);

    char* s = gran_to_string(text_val);
    TextOutA(g_gran_hdc_mem, (int)x_val.as.number, (int)y_val.as.number, s, (int)strlen(s));
    free(s);

    SelectObject(g_gran_hdc_mem, old_f);
    DeleteObject(font);
#endif
    return gran_val_null();
}

GranValue gran_is_key_down(GranValue key_val) {
#ifdef _WIN32
    int vk = _gran_parse_vkey(key_val);
    if (vk >= 0 && vk < 256) {
        return gran_val_bool(g_key_down[vk]);
    }
#endif
    return gran_val_bool(false);
}

GranValue gran_is_key_pressed(GranValue key_val) {
#ifdef _WIN32
    int vk = _gran_parse_vkey(key_val);
    if (vk >= 0 && vk < 256) {
        return gran_val_bool(g_key_pressed[vk]);
    }
#endif
    return gran_val_bool(false);
}

GranValue gran_mouse_x(void) {
#ifdef _WIN32
    return gran_val_number((double)g_mouse_x);
#else
    return gran_val_number(0);
#endif
}

GranValue gran_mouse_y(void) {
#ifdef _WIN32
    return gran_val_number((double)g_mouse_y);
#else
    return gran_val_number(0);
#endif
}

GranValue gran_is_mouse_down(GranValue btn_val) {
#ifdef _WIN32
    int btn = 0;
    if (btn_val.type == GRAN_VAL_STRING && btn_val.as.string) {
        if (_stricmp(btn_val.as.string, "RIGHT") == 0 || _stricmp(btn_val.as.string, "DROIT") == 0) btn = 1;
        else if (_stricmp(btn_val.as.string, "MIDDLE") == 0 || _stricmp(btn_val.as.string, "MILIEU") == 0) btn = 2;
    } else if (btn_val.type == GRAN_VAL_NUMBER) {
        btn = (int)btn_val.as.number;
    }
    if (btn >= 0 && btn < 3) return gran_val_bool(g_mouse_down[btn]);
#endif
    return gran_val_bool(false);
}

GranValue gran_is_mouse_pressed(GranValue btn_val) {
#ifdef _WIN32
    int btn = 0;
    if (btn_val.type == GRAN_VAL_STRING && btn_val.as.string) {
        if (_stricmp(btn_val.as.string, "RIGHT") == 0 || _stricmp(btn_val.as.string, "DROIT") == 0) btn = 1;
        else if (_stricmp(btn_val.as.string, "MIDDLE") == 0 || _stricmp(btn_val.as.string, "MILIEU") == 0) btn = 2;
    } else if (btn_val.type == GRAN_VAL_NUMBER) {
        btn = (int)btn_val.as.number;
    }
    if (btn >= 0 && btn < 3) return gran_val_bool(g_mouse_pressed[btn]);
#endif
    return gran_val_bool(false);
}

GranValue gran_get_delta_time(void) {
#ifdef _WIN32
    return gran_val_number(g_delta_time);
#else
    return gran_val_number(0.016);
#endif
}

GranValue gran_get_fps(void) {
#ifdef _WIN32
    return gran_val_number(g_fps);
#else
    return gran_val_number(60.0);
#endif
}

GranValue gran_set_target_fps(GranValue fps_val) {
#ifdef _WIN32
    g_target_fps = (int)fps_val.as.number;
#endif
    return gran_val_null();
}

GranValue gran_play_sound_beep(GranValue freq_val, GranValue dur_val) {
#ifdef _WIN32
    DWORD freq = (DWORD)freq_val.as.number;
    DWORD dur = (DWORD)dur_val.as.number;
    if (freq > 0 && dur > 0) {
        Beep(freq, dur);
    }
#endif
    return gran_val_null();
}

// --- ARGUMENTS LIGNE DE COMMANDE ---
static GranValue g_cli_args = { GRAN_VAL_NULL, { .entity = NULL } };

void gran_init_args(int argc, char** argv) {
    GranList* list = (GranList*)malloc(sizeof(GranList));
    list->capacity = argc > 0 ? (size_t)argc : 4;
    list->length = (size_t)argc;
    list->items = (GranValue*)malloc(sizeof(GranValue) * list->capacity);
    for (int i = 0; i < argc; i++) {
        list->items[i] = gran_val_string(argv[i]);
    }
    g_cli_args.type = GRAN_VAL_LIST;
    g_cli_args.as.list = list;
}

GranValue gran_get_args(void) {
    if (g_cli_args.type != GRAN_VAL_LIST) {
        g_cli_args = gran_val_list(0);
    }
    return g_cli_args;
}

// --- SYSTÈME DE FICHIERS (I/O) ---
GranValue gran_file_read(GranValue path_val) {
    char* path = gran_to_string(path_val);
    FILE* f = fopen(path, "rb");
    free(path);
    if (!f) return gran_val_null();

    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return gran_val_null(); }
    long sz = ftell(f);
    if (sz < 0) { fclose(f); return gran_val_null(); }
    fseek(f, 0, SEEK_SET);

    char* buf = (char*)malloc((size_t)sz + 1);
    if (!buf) { fclose(f); return gran_val_null(); }
    size_t read_bytes = sz > 0 ? fread(buf, 1, (size_t)sz, f) : 0;
    buf[read_bytes] = '\0';
    fclose(f);

    GranValue v;
    v.type = GRAN_VAL_STRING;
    v.as.string = buf;
    return v;
}

GranValue gran_file_write(GranValue path_val, GranValue content_val) {
    char* path = gran_to_string(path_val);
    char* content = gran_to_string(content_val);
    FILE* f = fopen(path, "wb");
    free(path);
    if (!f) {
        free(content);
        return gran_val_bool(false);
    }
    fputs(content, f);
    fclose(f);
    free(content);
    return gran_val_bool(true);
}

GranValue gran_file_append(GranValue path_val, GranValue content_val) {
    char* path = gran_to_string(path_val);
    char* content = gran_to_string(content_val);
    FILE* f = fopen(path, "ab");
    free(path);
    if (!f) {
        free(content);
        return gran_val_bool(false);
    }
    fputs(content, f);
    fclose(f);
    free(content);
    return gran_val_bool(true);
}

GranValue gran_file_exists(GranValue path_val) {
    char* path = gran_to_string(path_val);
    FILE* f = fopen(path, "rb");
    free(path);
    if (f) {
        fclose(f);
        return gran_val_bool(true);
    }
    return gran_val_bool(false);
}

GranValue gran_file_remove(GranValue path_val) {
    char* path = gran_to_string(path_val);
    int res = remove(path);
    free(path);
    return gran_val_bool(res == 0);
}

GranValue gran_file_write_bytes(GranValue path_val, GranValue bytes_val) {
    char* path = gran_to_string(path_val);
    FILE* f = fopen(path, "wb");
    free(path);
    if (!f) return gran_val_bool(false);
    if (bytes_val.type == GRAN_VAL_LIST) {
        GranList* list = bytes_val.as.list;
        unsigned char* buf = (unsigned char*)malloc(list->length > 0 ? list->length : 1);
        if (!buf) { fclose(f); return gran_val_bool(false); }
        for (size_t i = 0; i < list->length; i++) {
            long long bv = (long long)gran_as_num(list->items[i]);
            buf[i] = (unsigned char)(bv & 0xFF);
        }
        if (list->length > 0) fwrite(buf, 1, list->length, f);
        free(buf);
    }
    fclose(f);
    return gran_val_bool(true);
}

GranValue gran_file_read_bytes(GranValue path_val) {
    char* path = gran_to_string(path_val);
    FILE* f = fopen(path, "rb");
    free(path);
    if (!f) return gran_val_null();
    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return gran_val_null(); }
    long sz = ftell(f);
    if (sz < 0) { fclose(f); return gran_val_null(); }
    fseek(f, 0, SEEK_SET);
    unsigned char* buf = (unsigned char*)malloc(sz > 0 ? (size_t)sz : 1);
    if (!buf) { fclose(f); return gran_val_null(); }
    size_t read_bytes = sz > 0 ? fread(buf, 1, (size_t)sz, f) : 0;
    fclose(f);
    GranList* list = (GranList*)malloc(sizeof(GranList));
    list->capacity = read_bytes > 4 ? read_bytes : 4;
    list->length = read_bytes;
    list->items = (GranValue*)malloc(sizeof(GranValue) * list->capacity);
    for (size_t i = 0; i < read_bytes; i++) {
        list->items[i] = gran_val_number((double)buf[i]);
    }
    free(buf);
    GranValue v;
    v.type = GRAN_VAL_LIST;
    v.as.list = list;
    return v;
}

// --- SÉRIALISATION JSON ---
typedef struct {
    char* data;
    size_t length;
    size_t capacity;
} JsonBuffer;

static void json_buf_init(JsonBuffer* b) {
    b->capacity = 128;
    b->length = 0;
    b->data = (char*)malloc(b->capacity);
    b->data[0] = '\0';
}

static void json_buf_append(JsonBuffer* b, const char* str) {
    size_t len = strlen(str);
    while (b->length + len + 1 > b->capacity) {
        b->capacity *= 2;
        b->data = (char*)realloc(b->data, b->capacity);
    }
    memcpy(b->data + b->length, str, len);
    b->length += len;
    b->data[b->length] = '\0';
}

static void json_buf_append_escaped(JsonBuffer* b, const char* s) {
    json_buf_append(b, "\"");
    if (!s) s = "";
    for (; *s; s++) {
        unsigned char uc = (unsigned char)*s;
        if (uc == '"') json_buf_append(b, "\\\"");
        else if (uc == '\\') json_buf_append(b, "\\\\");
        else if (uc == '\b') json_buf_append(b, "\\b");
        else if (uc == '\f') json_buf_append(b, "\\f");
        else if (uc == '\n') json_buf_append(b, "\\n");
        else if (uc == '\r') json_buf_append(b, "\\r");
        else if (uc == '\t') json_buf_append(b, "\\t");
        else if (uc < 0x20) {
            char esc[8];
            snprintf(esc, sizeof(esc), "\\u%04x", (unsigned int)uc);
            json_buf_append(b, esc);
        } else {
            char ch[2] = { *s, '\0' };
            json_buf_append(b, ch);
        }
    }
    json_buf_append(b, "\"");
}

static void json_encode_rec(JsonBuffer* b, GranValue val) {
    if (val.type == GRAN_VAL_NULL) {
        json_buf_append(b, "null");
    } else if (val.type == GRAN_VAL_BOOL) {
        json_buf_append(b, val.as.boolean ? "true" : "false");
    } else if (val.type == GRAN_VAL_NUMBER) {
        char nbuf[64];
        if (floor(val.as.number) == val.as.number && fabs(val.as.number) < 1e15) {
            snprintf(nbuf, sizeof(nbuf), "%lld", (long long)val.as.number);
        } else {
            snprintf(nbuf, sizeof(nbuf), "%.15g", val.as.number);
        }
        json_buf_append(b, nbuf);
    } else if (val.type == GRAN_VAL_STRING) {
        json_buf_append_escaped(b, val.as.string);
    } else if (val.type == GRAN_VAL_LIST) {
        json_buf_append(b, "[");
        GranList* l = val.as.list;
        for (size_t i = 0; i < l->length; i++) {
            if (i > 0) json_buf_append(b, ", ");
            json_encode_rec(b, l->items[i]);
        }
        json_buf_append(b, "]");
    } else if (val.type == GRAN_VAL_MAP) {
        json_buf_append(b, "{");
        GranMap* m = val.as.map;
        for (size_t i = 0; i < m->count; i++) {
            if (i > 0) json_buf_append(b, ", ");
            json_buf_append_escaped(b, m->keys[i]);
            json_buf_append(b, ": ");
            json_encode_rec(b, m->values[i]);
        }
        json_buf_append(b, "}");
    } else if (val.type == GRAN_VAL_ENTITY) {
        json_buf_append(b, "{");
        GranEntity* e = val.as.entity;
        json_buf_append(b, "\"_type\": ");
        json_buf_append_escaped(b, e->type_name);
        for (size_t i = 0; i < e->count; i++) {
            json_buf_append(b, ", ");
            json_buf_append_escaped(b, e->keys[i]);
            json_buf_append(b, ": ");
            json_encode_rec(b, e->values[i]);
        }
        json_buf_append(b, "}");
    } else {
        json_buf_append(b, "null");
    }
}

GranValue gran_json_encode(GranValue val) {
    JsonBuffer b;
    json_buf_init(&b);
    json_encode_rec(&b, val);
    GranValue res;
    res.type = GRAN_VAL_STRING;
    res.as.string = b.data;
    return res;
}

typedef struct {
    const char* src;
    size_t pos;
    size_t len;
} JsonParser;

static void json_skip_ws(JsonParser* p) {
    while (p->pos < p->len && isspace((unsigned char)p->src[p->pos])) {
        p->pos++;
    }
}

static char json_peek(JsonParser* p) {
    json_skip_ws(p);
    if (p->pos < p->len) return p->src[p->pos];
    return '\0';
}

static GranValue json_parse_val(JsonParser* p);

static char* json_parse_str_raw(JsonParser* p) {
    json_skip_ws(p);
    if (p->pos >= p->len || p->src[p->pos] != '"') return strdup("");
    p->pos++; // skip "
    size_t cap = 32;
    size_t len = 0;
    char* buf = (char*)malloc(cap);
    while (p->pos < p->len && p->src[p->pos] != '"') {
        char ch = p->src[p->pos++];
        if (ch == '\\' && p->pos < p->len) {
            char esc = p->src[p->pos++];
            if (esc == 'n') ch = '\n';
            else if (esc == 't') ch = '\t';
            else if (esc == 'r') ch = '\r';
            else if (esc == '"') ch = '"';
            else if (esc == '\\') ch = '\\';
            else ch = esc;
        }
        if (len + 2 > cap) {
            cap *= 2;
            buf = (char*)realloc(buf, cap);
        }
        buf[len++] = ch;
    }
    if (p->pos < p->len && p->src[p->pos] == '"') p->pos++;
    buf[len] = '\0';
    return buf;
}

static GranValue json_parse_val(JsonParser* p) {
    json_skip_ws(p);
    if (p->pos >= p->len) return gran_val_null();
    char c = p->src[p->pos];
    if (c == 'n' && strncmp(p->src + p->pos, "null", 4) == 0) {
        p->pos += 4;
        return gran_val_null();
    }
    if (c == 't' && strncmp(p->src + p->pos, "true", 4) == 0) {
        p->pos += 4;
        return gran_val_bool(true);
    }
    if (c == 'f' && strncmp(p->src + p->pos, "false", 5) == 0) {
        p->pos += 5;
        return gran_val_bool(false);
    }
    if (c == '"') {
        char* s = json_parse_str_raw(p);
        GranValue v = gran_val_string(s);
        free(s);
        return v;
    }
    if (c == '[') {
        p->pos++; // skip [
        GranValue list_val = gran_val_list(0);
        json_skip_ws(p);
        if (json_peek(p) == ']') {
            p->pos++;
            return list_val;
        }
        while (p->pos < p->len) {
            GranValue item = json_parse_val(p);
            gran_list_add(list_val, item);
            json_skip_ws(p);
            if (p->pos < p->len && p->src[p->pos] == ',') {
                p->pos++;
            } else if (p->pos < p->len && p->src[p->pos] == ']') {
                p->pos++;
                break;
            } else {
                break;
            }
        }
        return list_val;
    }
    if (c == '{') {
        p->pos++; // skip {
        GranValue map_val = gran_val_map(0);
        json_skip_ws(p);
        if (json_peek(p) == '}') {
            p->pos++;
            return map_val;
        }
        while (p->pos < p->len) {
            json_skip_ws(p);
            if (json_peek(p) == '}') {
                p->pos++;
                break;
            }
            char* key = json_parse_str_raw(p);
            json_skip_ws(p);
            if (p->pos < p->len && p->src[p->pos] == ':') p->pos++;
            GranValue val = json_parse_val(p);
            GranValue key_val = gran_val_string(key);
            gran_map_set(map_val, key_val, val);
            free(key_val.as.string);
            free(key);
            json_skip_ws(p);
            if (p->pos < p->len && p->src[p->pos] == ',') {
                p->pos++;
            } else if (p->pos < p->len && p->src[p->pos] == '}') {
                p->pos++;
                break;
            } else {
                break;
            }
        }
        return map_val;
    }
    if (c == '-' || isdigit((unsigned char)c)) {
        char* endp = NULL;
        double d = strtod(p->src + p->pos, &endp);
        p->pos = (size_t)(endp - p->src);
        return gran_val_number(d);
    }
    p->pos++;
    return gran_val_null();
}

GranValue gran_json_decode(GranValue json_str_val) {
    char* src = gran_to_string(json_str_val);
    JsonParser parser;
    parser.src = src;
    parser.pos = 0;
    parser.len = strlen(src);
    GranValue res = json_parse_val(&parser);
    free(src);
    return res;
}

// --- BOÎTE À OUTILS MATHÉMATIQUES ---
GranValue gran_math_sin(GranValue x_val) {
    return gran_val_number(sin(x_val.as.number));
}

GranValue gran_math_cos(GranValue x_val) {
    return gran_val_number(cos(x_val.as.number));
}

GranValue gran_math_tan(GranValue x_val) {
    return gran_val_number(tan(x_val.as.number));
}

GranValue gran_math_atan2(GranValue y_val, GranValue x_val) {
    return gran_val_number(atan2(y_val.as.number, x_val.as.number));
}

GranValue gran_math_sqrt(GranValue x_val) {
    double n = x_val.as.number;
    return gran_val_number(sqrt(n < 0 ? 0 : n));
}

GranValue gran_math_pow(GranValue b_val, GranValue e_val) {
    return gran_val_number(pow(b_val.as.number, e_val.as.number));
}

GranValue gran_math_abs(GranValue x_val) {
    return gran_val_number(fabs(x_val.as.number));
}

GranValue gran_math_min(GranValue a_val, GranValue b_val) {
    return gran_val_number(a_val.as.number < b_val.as.number ? a_val.as.number : b_val.as.number);
}

GranValue gran_math_max(GranValue a_val, GranValue b_val) {
    return gran_val_number(a_val.as.number > b_val.as.number ? a_val.as.number : b_val.as.number);
}

GranValue gran_math_floor(GranValue x_val) {
    return gran_val_number(floor(x_val.as.number));
}

GranValue gran_math_ceil(GranValue x_val) {
    return gran_val_number(ceil(x_val.as.number));
}

GranValue gran_math_round(GranValue x_val) {
    return gran_val_number(round(x_val.as.number));
}

GranValue gran_math_deg_to_rad(GranValue deg_val) {
    return gran_val_number(deg_val.as.number * (3.14159265358979323846 / 180.0));
}

GranValue gran_math_rad_to_deg(GranValue rad_val) {
    return gran_val_number(rad_val.as.number * (180.0 / 3.14159265358979323846));
}

GranValue gran_math_clamp(GranValue val, GranValue min_val, GranValue max_val) {
    double v = val.as.number;
    double mn = min_val.as.number;
    double mx = max_val.as.number;
    if (v < mn) v = mn;
    if (v > mx) v = mx;
    return gran_val_number(v);
}

GranValue gran_math_lerp(GranValue a_val, GranValue b_val, GranValue t_val) {
    double a = a_val.as.number;
    double b = b_val.as.number;
    double t = t_val.as.number;
    return gran_val_number(a + t * (b - a));
}

GranValue gran_math_distance(GranValue x1_val, GranValue y1_val, GranValue x2_val, GranValue y2_val) {
    double dx = x2_val.as.number - x1_val.as.number;
    double dy = y2_val.as.number - y1_val.as.number;
    return gran_val_number(sqrt(dx * dx + dy * dy));
}

// --- COLLISIONS 2D & GÉOMÉTRIE ---
GranValue gran_collision_rect(GranValue x1_val, GranValue y1_val, GranValue w1_val, GranValue h1_val,
                             GranValue x2_val, GranValue y2_val, GranValue w2_val, GranValue h2_val) {
    double x1 = x1_val.as.number;
    double y1 = y1_val.as.number;
    double w1 = w1_val.as.number;
    double h1 = h1_val.as.number;
    double x2 = x2_val.as.number;
    double y2 = y2_val.as.number;
    double w2 = w2_val.as.number;
    double h2 = h2_val.as.number;

    bool overlap = (x1 < x2 + w2) && (x1 + w1 > x2) &&
                   (y1 < y2 + h2) && (y1 + h1 > y2);
    return gran_val_bool(overlap);
}

GranValue gran_collision_circle(GranValue x1_val, GranValue y1_val, GranValue r1_val,
                               GranValue x2_val, GranValue y2_val, GranValue r2_val) {
    double dx = x2_val.as.number - x1_val.as.number;
    double dy = y2_val.as.number - y1_val.as.number;
    double r_sum = r1_val.as.number + r2_val.as.number;
    return gran_val_bool((dx * dx + dy * dy) <= (r_sum * r_sum));
}

// --- VECTEURS 2D ---
GranValue gran_vec2(GranValue x_val, GranValue y_val) {
    return gran_val_map(2, "x", x_val, "y", y_val);
}

GranValue gran_vec2_add(GranValue v1_val, GranValue v2_val) {
    GranValue kx = gran_val_string("x");
    GranValue ky = gran_val_string("y");
    GranValue x1 = gran_map_get(v1_val, kx);
    GranValue y1 = gran_map_get(v1_val, ky);
    GranValue x2 = gran_map_get(v2_val, kx);
    GranValue y2 = gran_map_get(v2_val, ky);
    free(kx.as.string);
    free(ky.as.string);
    return gran_vec2(gran_val_number(x1.as.number + x2.as.number), gran_val_number(y1.as.number + y2.as.number));
}

GranValue gran_vec2_sub(GranValue v1_val, GranValue v2_val) {
    GranValue kx = gran_val_string("x");
    GranValue ky = gran_val_string("y");
    GranValue x1 = gran_map_get(v1_val, kx);
    GranValue y1 = gran_map_get(v1_val, ky);
    GranValue x2 = gran_map_get(v2_val, kx);
    GranValue y2 = gran_map_get(v2_val, ky);
    free(kx.as.string);
    free(ky.as.string);
    return gran_vec2(gran_val_number(x1.as.number - x2.as.number), gran_val_number(y1.as.number - y2.as.number));
}

GranValue gran_vec2_mul(GranValue v_val, GranValue s_val) {
    GranValue kx = gran_val_string("x");
    GranValue ky = gran_val_string("y");
    GranValue x = gran_map_get(v_val, kx);
    GranValue y = gran_map_get(v_val, ky);
    free(kx.as.string);
    free(ky.as.string);
    double s = s_val.as.number;
    return gran_vec2(gran_val_number(x.as.number * s), gran_val_number(y.as.number * s));
}

GranValue gran_vec2_len(GranValue v_val) {
    GranValue kx = gran_val_string("x");
    GranValue ky = gran_val_string("y");
    GranValue x = gran_map_get(v_val, kx);
    GranValue y = gran_map_get(v_val, ky);
    free(kx.as.string);
    free(ky.as.string);
    return gran_val_number(sqrt(x.as.number * x.as.number + y.as.number * y.as.number));
}

GranValue gran_vec2_normalize(GranValue v_val) {
    GranValue kx = gran_val_string("x");
    GranValue ky = gran_val_string("y");
    GranValue x = gran_map_get(v_val, kx);
    GranValue y = gran_map_get(v_val, ky);
    free(kx.as.string);
    free(ky.as.string);
    double len = sqrt(x.as.number * x.as.number + y.as.number * y.as.number);
    if (len == 0.0) return gran_vec2(gran_val_number(0), gran_val_number(0));
    return gran_vec2(gran_val_number(x.as.number / len), gran_val_number(y.as.number / len));
}

GranValue gran_vec2_dist(GranValue v1_val, GranValue v2_val) {
    GranValue kx = gran_val_string("x");
    GranValue ky = gran_val_string("y");
    GranValue x1 = gran_map_get(v1_val, kx);
    GranValue y1 = gran_map_get(v1_val, ky);
    GranValue x2 = gran_map_get(v2_val, kx);
    GranValue y2 = gran_map_get(v2_val, ky);
    free(kx.as.string);
    free(ky.as.string);
    double dx = x2.as.number - x1.as.number;
    double dy = y2.as.number - y1.as.number;
    return gran_val_number(sqrt(dx * dx + dy * dy));
}

// --- MÉTHODES SUR LES CHAÎNES & LISTES ---
GranValue gran_string_trim(GranValue str_val) {
    char* s = gran_to_string(str_val);
    char* start = s;
    while (*start && isspace((unsigned char)*start)) start++;
    char* end = start + strlen(start);
    while (end > start && isspace((unsigned char)*(end - 1))) end--;
    size_t len = (size_t)(end - start);
    char* res = (char*)malloc(len + 1);
    memcpy(res, start, len);
    res[len] = '\0';
    free(s);
    GranValue v;
    v.type = GRAN_VAL_STRING;
    v.as.string = res;
    return v;
}

// --- UTILITAIRES SYSTÈME & CARACTÈRES ---
GranValue gran_ord(GranValue s_val) {
    if (s_val.type != GRAN_VAL_STRING || strlen(s_val.as.string) == 0) {
        return gran_val_number(0);
    }
    unsigned char c = (unsigned char)s_val.as.string[0];
    return gran_val_number((double)c);
}

GranValue gran_chr(GranValue n_val) {
    char buf[2] = { '\0', '\0' };
    if (n_val.type == GRAN_VAL_NUMBER) {
        buf[0] = (char)((int)n_val.as.number);
    }
    return gran_val_string(buf);
}

GranValue gran_system(GranValue cmd_val) {
    char* s = gran_to_string(cmd_val);
    int res = system(s);
    free(s);
    return gran_val_number((double)res);
}

GranValue gran_builtin_str(GranValue val) {
    char* s = gran_to_string(val);
    GranValue v;
    v.type = GRAN_VAL_STRING;
    v.as.string = s;
    return v;
}


GranValue gran_string_to_upper(GranValue str_val) {
    char* s = gran_to_string(str_val);
    for (char* p = s; *p; p++) *p = (char)toupper((unsigned char)*p);
    GranValue v;
    v.type = GRAN_VAL_STRING;
    v.as.string = s;
    return v;
}

GranValue gran_string_to_lower(GranValue str_val) {
    char* s = gran_to_string(str_val);
    for (char* p = s; *p; p++) *p = (char)tolower((unsigned char)*p);
    GranValue v;
    v.type = GRAN_VAL_STRING;
    v.as.string = s;
    return v;
}

GranValue gran_string_contains(GranValue str_val, GranValue sub_val) {
    char* s = gran_to_string(str_val);
    char* sub = gran_to_string(sub_val);
    bool found = (strstr(s, sub) != NULL);
    free(s);
    free(sub);
    return gran_val_bool(found);
}

GranValue gran_string_replace(GranValue str_val, GranValue old_val, GranValue new_val) {
    char* src = gran_to_string(str_val);
    char* old_s = gran_to_string(old_val);
    char* new_s = gran_to_string(new_val);
    size_t old_len = strlen(old_s);
    size_t new_len = strlen(new_s);
    if (old_len == 0) {
        free(old_s);
        free(new_s);
        GranValue v;
        v.type = GRAN_VAL_STRING;
        v.as.string = src;
        return v;
    }
    size_t cnt = 0;
    const char* ins = src;
    char* tmp;
    while ((tmp = strstr(ins, old_s))) {
        cnt++;
        ins = tmp + old_len;
    }
    size_t dest_len = strlen(src) + cnt * (new_len > old_len ? (new_len - old_len) : 0);
    char* dest = (char*)malloc(dest_len + 1);
    char* d = dest;
    ins = src;
    while (cnt--) {
        tmp = strstr(ins, old_s);
        size_t part_len = (size_t)(tmp - ins);
        memcpy(d, ins, part_len);
        d += part_len;
        memcpy(d, new_s, new_len);
        d += new_len;
        ins = tmp + old_len;
    }
    strcpy(d, ins);
    free(src);
    free(old_s);
    free(new_s);
    GranValue v;
    v.type = GRAN_VAL_STRING;
    v.as.string = dest;
    return v;
}

GranValue gran_string_substring(GranValue str_val, GranValue start_val, GranValue end_val) {
    char* s = gran_to_string(str_val);
    long long len = (long long)strlen(s);
    long long start = (long long)start_val.as.number;
    long long end = (end_val.type == GRAN_VAL_NULL) ? len : (long long)end_val.as.number;
    if (start < 0) start += len;
    if (start < 0) start = 0;
    if (start > len) start = len;
    if (end < 0) end += len;
    if (end < 0) end = 0;
    if (end > len) end = len;
    if (end < start) end = start;
    size_t sub_len = (size_t)(end - start);
    char* res = (char*)malloc(sub_len + 1);
    memcpy(res, s + start, sub_len);
    res[sub_len] = '\0';
    free(s);
    GranValue v;
    v.type = GRAN_VAL_STRING;
    v.as.string = res;
    return v;
}

GranValue gran_string_split(GranValue str_val, GranValue delim_val) {
    char* s = gran_to_string(str_val);
    char* delim = gran_to_string(delim_val);
    size_t dlen = strlen(delim);
    GranValue list_val = gran_val_list(0);
    if (dlen == 0) {
        for (size_t i = 0; s[i]; i++) {
            char ch[2] = { s[i], '\0' };
            gran_list_add(list_val, gran_val_string(ch));
        }
    } else {
        char* cur = s;
        char* next;
        while ((next = strstr(cur, delim)) != NULL) {
            *next = '\0';
            gran_list_add(list_val, gran_val_string(cur));
            cur = next + dlen;
        }
        gran_list_add(list_val, gran_val_string(cur));
    }
    free(s);
    free(delim);
    return list_val;
}

GranValue gran_list_join(GranValue list_val, GranValue delim_val) {
    if (list_val.type != GRAN_VAL_LIST) return gran_val_string("");
    GranList* l = list_val.as.list;
    char* delim = gran_to_string(delim_val);
    size_t dlen = strlen(delim);
    if (l->length == 0) {
        free(delim);
        return gran_val_string("");
    }
    char** parts = (char**)malloc(sizeof(char*) * l->length);
    size_t* lens = (size_t*)malloc(sizeof(size_t) * l->length);
    size_t total_len = 0;
    for (size_t i = 0; i < l->length; i++) {
        parts[i] = gran_to_string(l->items[i]);
        lens[i] = strlen(parts[i]);
        total_len += lens[i];
        if (i > 0) total_len += dlen;
    }
    char* res = (char*)malloc(total_len + 1);
    char* cur = res;
    for (size_t i = 0; i < l->length; i++) {
        if (i > 0 && dlen > 0) {
            memcpy(cur, delim, dlen);
            cur += dlen;
        }
        if (lens[i] > 0) {
            memcpy(cur, parts[i], lens[i]);
            cur += lens[i];
        }
        free(parts[i]);
    }
    *cur = '\0';
    free(lens);
    free(parts);
    free(delim);
    GranValue v;
    v.type = GRAN_VAL_STRING;
    v.as.string = res;
    return v;
}
