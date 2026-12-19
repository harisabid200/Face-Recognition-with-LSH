#include <cstddef>
#include <iostream>
#include <sstream>
#include <string>

#include "../cpp/gallery_import.hpp"
#include "../cpp/lsh_index.hpp"
#include "../cpp/search.hpp"
#include "../cpp/predicted_components.hpp"
#include "../cpp/raw_group.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static const char* face_a =
    "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
static const char* face_b =
    "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
static const char* face_c =
    "2a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";

static std::string csv_row(const char* face_id, const char* first_value)
{
    std::string result = face_id;
    result += ',';
    result += first_value;
    for (std::size_t i = 1; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        result += ",0";
    }
    result += '\n';
    return result;
}

static bool engine01()
{
    std::string csv = "SFRGALLERY,1,128,3\n";
    csv += csv_row(face_a, "1");
    csv += csv_row(face_b, "1");
    csv += csv_row(face_c, "-1");
    std::istringstream input(csv);

    DynamicArray<GalleryRecord> gallery;
    GalleryImportError import_error = GalleryImportError::NONE;
    CHECK(import_gallery(input, gallery, &import_error));
    CHECK(import_error == GalleryImportError::NONE);
    CHECK(gallery.size() == 3);
    CHECK(gallery.get(0)->face_id == face_a);
    CHECK(gallery.get(1)->face_id == face_b);
    CHECK(gallery.get(2)->face_id == face_c);

    LshIndex index;
    LshIndexError index_error = LshIndexError::NONE;
    CHECK(index.build(gallery, 4, 2, 17, &index_error));
    CHECK(index.ready() && index.k() == 4 && index.l() == 2);
    CHECK(index.seed() == 17 && index.gallery_count() == 3);

    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    CHECK(collector.initialize(gallery.size(), &candidate_error));
    SearchResult lsh, exact;
    SearchError search_error = SearchError::NONE;
    const double* query = gallery.get(0)->embedding;
    CHECK(search_lsh(gallery, index, collector, query, 128, 3,
                     lsh, &search_error));
    CHECK(search_exact(gallery, query, 128, 3, exact, &search_error));
    CHECK(lsh.k == 4 && lsh.l == 2 && lsh.seed == 17);
    CHECK(lsh.candidate_count == 2 && lsh.comparison_count == 2);
    CHECK(lsh.bucket_entries_visited == 4 && lsh.ranked.size() == 2);
    CHECK(exact.k == 0 && exact.l == 0 && exact.seed == 0);
    CHECK(exact.candidate_count == 3 && exact.comparison_count == 3);
    CHECK(exact.bucket_entries_visited == 0 && exact.ranked.size() == 3);
    CHECK(lsh.ranked.get(0)->record_index == 0);
    CHECK(lsh.ranked.get(1)->record_index == 1);
    CHECK(exact.ranked.get(0)->record_index == 0);
    CHECK(exact.ranked.get(1)->record_index == 1);
    CHECK(exact.ranked.get(2)->record_index == 2);
    CHECK(lsh.ranked.get(0)->score == 1.0);
    CHECK(lsh.ranked.get(1)->score == 1.0);
    CHECK(exact.ranked.get(0)->score == 1.0);
    CHECK(exact.ranked.get(1)->score == 1.0);
    CHECK(exact.ranked.get(2)->score == -1.0);

    PredictedComponents components;
    GroupBuildError build_error = GroupBuildError::NONE;
    CHECK(components.build(gallery, index, "synthetic-engine-01",
                           1.0, &build_error));
    CHECK(components.unique_pairs() == 1);
    CHECK(components.scored_pairs() == 1);
    CHECK(components.accepted_edges() == 1);
    CHECK(components.component_count() == 2);
    RawGroupResult lsh_group, exact_group;
    ResolveGroupError resolve_error = ResolveGroupError::NONE;
    CHECK(resolve_raw_group(lsh, gallery, index, components,
                            "synthetic-engine-01", true, 1.0,
                            lsh_group, &resolve_error));
    CHECK(resolve_raw_group(exact, gallery, index, components,
                            "synthetic-engine-01", true, 1.0,
                            exact_group, &resolve_error));
    CHECK(lsh_group.status == GroupStatus::AVAILABLE);
    CHECK(exact_group.status == GroupStatus::AVAILABLE);
    CHECK(lsh_group.face_ids.size() == 2);
    CHECK(exact_group.face_ids.size() == 2);
    CHECK(*lsh_group.face_ids.get(0) == face_a);
    CHECK(*lsh_group.face_ids.get(1) == face_b);
    CHECK(*exact_group.face_ids.get(0) == face_a);
    CHECK(*exact_group.face_ids.get(1) == face_b);
    return true;
}

int main()
{
    if (!engine01())
    {
        std::cout << "FAIL ENGINE-01\n";
        return 1;
    }
    std::cout << "PASS ENGINE-01\n";
    return 0;
}
