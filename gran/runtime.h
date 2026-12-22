#ifndef GRAN_RUNTIME_H
#define GRAN_RUNTIME_H

#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include <ctype.h>
#include <math.h>
#include <stdarg.h>
#include <time.h>
#include <setjmp.h>
#include <limits.h>
#include <stdint.h>

#ifdef _WIN32
#include <windows.h>
#endif

typedef enum {
    GRAN_VAL_NULL,
    GRAN_VAL_BOOL,
    GRAN_VAL_NUMBER,
    GRAN_VAL_STRING,
    GRAN_VAL_LIST,
    GRAN_VAL_ENTITY,
    GRAN_VAL_MAP
} GranValueType;

typedef struct GranValue GranValue;
typedef struct GranList GranList;
typedef struct GranEntity GranEntity;
typedef struct GranMap GranMap;

struct GranList {
    GranValue* items;
    size_t length;
    size_t capacity;
};

struct GranEntity {
    char* type_name;
    char** keys;
    GranValue* values;
    size_t count;
    size_t capacity;
};

struct GranMap {
    char** keys;
    GranValue* values;
    size_t count;
    size_t capacity;
};

struct GranValue {
    GranValueType type;
    union {
        bool boolean;
        double number;
        char* string;
        GranList* list;
        GranEntity* entity;
        GranMap* map;
    } as;
};

// Initialisation globale du runtime
void gran_runtime_init(void);

// Constructeurs
GranValue gran_val_null(void);
GranValue gran_val_bool(bool b);
GranValue gran_val_number(double n);
GranValue gran_val_string(const char* s);
GranValue gran_val_list(size_t count, ...);
GranValue gran_val_entity(const char* type_name);

// Entités : Propriétés
GranValue gran_entity_get(GranValue entity_val, const char* field);
GranValue gran_entity_set(GranValue entity_val, const char* field, GranValue val);

// Opérations arithmétiques & logiques
GranValue gran_add(GranValue a, GranValue b);
GranValue gran_sub(GranValue a, GranValue b);
GranValue gran_mul(GranValue a, GranValue b);
GranValue gran_div(GranValue a, GranValue b);
GranValue gran_mod(GranValue a, GranValue b);
GranValue gran_neg(GranValue a);
GranValue gran_not(GranValue a);

bool gran_is_truthy(GranValue a);

GranValue gran_eq(GranValue a, GranValue b);
GranValue gran_neq(GranValue a, GranValue b);
GranValue gran_lt(GranValue a, GranValue b);
GranValue gran_lte(GranValue a, GranValue b);
GranValue gran_gt(GranValue a, GranValue b);
GranValue gran_gte(GranValue a, GranValue b);

// Affichage
void gran_print(int count, ...);
char* gran_to_string(GranValue val);

// Streams sur les listes
GranValue gran_list_filter(GranValue list_val, GranValue (*predicate)(GranValue));
GranValue gran_list_map(GranValue list_val, GranValue (*transform)(GranValue));
GranValue gran_list_for_each(GranValue list_val, void (*action)(GranValue));
GranValue gran_list_reduce(GranValue list_val, GranValue (*reducer)(GranValue, GranValue), GranValue initial);
GranValue gran_list_find(GranValue list_val, GranValue (*predicate)(GranValue));
GranValue gran_list_any(GranValue list_val, GranValue (*predicate)(GranValue));
GranValue gran_list_all(GranValue list_val, GranValue (*predicate)(GranValue));
GranValue gran_list_count(GranValue list_val);

// Manipulation directe et méthodes de liste
GranValue gran_list_get(GranValue list_val, GranValue index_val);
GranValue gran_list_set(GranValue list_val, GranValue index_val, GranValue val);
GranValue gran_list_add(GranValue list_val, GranValue item);
GranValue gran_list_first(GranValue list_val);
GranValue gran_list_last(GranValue list_val);
GranValue gran_list_length(GranValue list_val);
GranValue gran_list_remove(GranValue list_val, GranValue index_val);
GranValue gran_list_insert(GranValue list_val, GranValue index_val, GranValue elem);
GranValue gran_list_slice(GranValue list_val, GranValue start_val, GranValue end_val);

// Dictionnaires / Maps
GranValue gran_val_map(size_t count, ...);
GranValue gran_val_map_kv(size_t count, ...);
GranValue gran_map_get(GranValue map_val, GranValue key_val);
GranValue gran_map_set(GranValue map_val, GranValue key_val, GranValue val);
GranValue gran_map_keys(GranValue map_val);
GranValue gran_map_values(GranValue map_val);
GranValue gran_map_has(GranValue map_val, GranValue key_val);
GranValue gran_contains(GranValue obj_val, GranValue item_val);
GranValue gran_map_remove(GranValue map_val, GranValue key_val);
GranValue gran_map_length(GranValue map_val);

// Bus d'Événements
typedef void (*GranEventHandler)(GranValue self, int arg_count, GranValue* args);
void gran_event_on(const char* type_name, const char* event_name, GranEventHandler handler);
void gran_event_emit(GranValue instance, const char* event_name, int arg_count, ...);

// Gestion des exceptions (try / catch / throw)
typedef struct GranTryContext {
    jmp_buf jmp;
    GranValue error_val;
    struct GranTryContext* prev;
} GranTryContext;

extern GranTryContext* g_gran_try_stack;
void gran_throw(GranValue error_val);

// Game Toolkit
GranValue gran_random(GranValue min_val, GranValue max_val);
GranValue gran_sleep(GranValue ms_val);
GranValue gran_input(GranValue prompt_val);

// --- MOTEUR GRAPHIQUE 2D & GAME LOOP ---
GranValue gran_window_open(GranValue title_val, GranValue width_val, GranValue height_val);
GranValue gran_window_is_open(void);
GranValue gran_window_update(void);
GranValue gran_window_close(void);
GranValue gran_window_title(GranValue title_val);

// Primitives de dessin 2D
GranValue gran_rgb(GranValue r_val, GranValue g_val, GranValue b_val);
GranValue gran_rgba(GranValue r_val, GranValue g_val, GranValue b_val, GranValue a_val);
GranValue gran_draw_clear(GranValue color_val);
GranValue gran_draw_rect(GranValue x_val, GranValue y_val, GranValue w_val, GranValue h_val, GranValue color_val);
GranValue gran_draw_rect_fill(GranValue x_val, GranValue y_val, GranValue w_val, GranValue h_val, GranValue color_val);
GranValue gran_draw_circle(GranValue x_val, GranValue y_val, GranValue r_val, GranValue color_val);
GranValue gran_draw_circle_fill(GranValue x_val, GranValue y_val, GranValue r_val, GranValue color_val);
GranValue gran_draw_line(GranValue x1_val, GranValue y1_val, GranValue x2_val, GranValue y2_val, GranValue color_val);
GranValue gran_draw_pixel(GranValue x_val, GranValue y_val, GranValue color_val);
GranValue gran_draw_text(GranValue x_val, GranValue y_val, GranValue text_val, GranValue size_val, GranValue color_val);

// Entrées clavier et souris
GranValue gran_is_key_down(GranValue key_val);
GranValue gran_is_key_pressed(GranValue key_val);
GranValue gran_mouse_x(void);
GranValue gran_mouse_y(void);
GranValue gran_is_mouse_down(GranValue btn_val);
GranValue gran_is_mouse_pressed(GranValue btn_val);

// Temps & Game loop
GranValue gran_get_delta_time(void);
GranValue gran_get_fps(void);
GranValue gran_set_target_fps(GranValue fps_val);
GranValue gran_play_sound_beep(GranValue freq_val, GranValue dur_val);

// --- SYSTÈME DE FICHIERS (I/O) ---
GranValue gran_file_read(GranValue path_val);
GranValue gran_file_write(GranValue path_val, GranValue content_val);
GranValue gran_file_append(GranValue path_val, GranValue content_val);
GranValue gran_file_exists(GranValue path_val);
GranValue gran_file_remove(GranValue path_val);
GranValue gran_file_write_bytes(GranValue path_val, GranValue bytes_val);
GranValue gran_file_read_bytes(GranValue path_val);

// --- SÉRIALISATION JSON ---
GranValue gran_json_encode(GranValue val);
GranValue gran_json_decode(GranValue json_str_val);

// --- ARGUMENTS LIGNE DE COMMANDE ---
void gran_init_args(int argc, char** argv);
GranValue gran_get_args(void);

// --- BOÎTE À OUTILS MATHÉMATIQUES ---
GranValue gran_math_sin(GranValue x_val);
GranValue gran_math_cos(GranValue x_val);
GranValue gran_math_tan(GranValue x_val);
GranValue gran_math_atan2(GranValue y_val, GranValue x_val);
GranValue gran_math_sqrt(GranValue x_val);
GranValue gran_math_pow(GranValue b_val, GranValue e_val);
GranValue gran_math_abs(GranValue x_val);
GranValue gran_math_min(GranValue a_val, GranValue b_val);
GranValue gran_math_max(GranValue a_val, GranValue b_val);
GranValue gran_math_floor(GranValue x_val);
GranValue gran_math_ceil(GranValue x_val);
GranValue gran_math_round(GranValue x_val);
GranValue gran_math_deg_to_rad(GranValue deg_val);
GranValue gran_math_rad_to_deg(GranValue rad_val);
GranValue gran_math_clamp(GranValue val, GranValue min_val, GranValue max_val);
GranValue gran_math_lerp(GranValue a_val, GranValue b_val, GranValue t_val);
GranValue gran_math_distance(GranValue x1_val, GranValue y1_val, GranValue x2_val, GranValue y2_val);

// --- COLLISIONS 2D & GÉOMÉTRIE ---
GranValue gran_collision_rect(GranValue x1_val, GranValue y1_val, GranValue w1_val, GranValue h1_val, GranValue x2_val, GranValue y2_val, GranValue w2_val, GranValue h2_val);
GranValue gran_collision_circle(GranValue x1_val, GranValue y1_val, GranValue r1_val, GranValue x2_val, GranValue y2_val, GranValue r2_val);

// --- VECTEURS 2D ---
GranValue gran_vec2(GranValue x_val, GranValue y_val);
GranValue gran_vec2_add(GranValue v1_val, GranValue v2_val);
GranValue gran_vec2_sub(GranValue v1_val, GranValue v2_val);
GranValue gran_vec2_mul(GranValue v_val, GranValue s_val);
GranValue gran_vec2_len(GranValue v_val);
GranValue gran_vec2_normalize(GranValue v_val);
GranValue gran_vec2_dist(GranValue v1_val, GranValue v2_val);

// --- MÉTHODES SUR LES CHAÎNES & LISTES ---
GranValue gran_string_trim(GranValue str_val);
GranValue gran_string_to_upper(GranValue str_val);
GranValue gran_string_to_lower(GranValue str_val);
GranValue gran_string_contains(GranValue str_val, GranValue sub_val);
GranValue gran_string_replace(GranValue str_val, GranValue old_val, GranValue new_val);
GranValue gran_string_substring(GranValue str_val, GranValue start_val, GranValue end_val);
GranValue gran_string_split(GranValue str_val, GranValue delim_val);
GranValue gran_list_join(GranValue list_val, GranValue delim_val);

// --- UTILITAIRES SYSTÈME & CARACTÈRES ---
GranValue gran_ord(GranValue s_val);
GranValue gran_chr(GranValue n_val);
GranValue gran_system(GranValue cmd_val);
GranValue gran_builtin_str(GranValue val);

#endif // GRAN_RUNTIME_H
