CXX := g++
CXXFLAGS := -std=c++14 -Wall -Wextra -pedantic
TEST_BIN_DIR := tests/bin
SMOKE_EXE := $(TEST_BIN_DIR)/toolchain_smoke.exe
DA_TEST_EXE := $(TEST_BIN_DIR)/test_dynamic_array.exe
DA_DEFAULT_EXE := $(TEST_BIN_DIR)/test_dynamic_array_default.exe
HASH_TEST_EXE := $(TEST_BIN_DIR)/test_hash_table.exe
HASH_DEFAULT_EXE := $(TEST_BIN_DIR)/test_hash_table_default.exe
HEAP_TEST_EXE := $(TEST_BIN_DIR)/test_max_heap.exe
HEAP_DEFAULT_EXE := $(TEST_BIN_DIR)/test_max_heap_default.exe
UF_TEST_EXE := $(TEST_BIN_DIR)/test_union_find.exe
UF_DEFAULT_EXE := $(TEST_BIN_DIR)/test_union_find_default.exe
RECORD_TEST_EXE := $(TEST_BIN_DIR)/test_gallery_record.exe
IMPORT_TEST_EXE := $(TEST_BIN_DIR)/test_gallery_import.exe
IMPORT_FAILURE_EXE := $(TEST_BIN_DIR)/test_gallery_import_failure.exe
LSH_SIGNATURE_EXE := $(TEST_BIN_DIR)/test_lsh_signature.exe
LSH_FAILURE_EXE := $(TEST_BIN_DIR)/test_lsh_signature_failure.exe
LSH_INDEX_EXE := $(TEST_BIN_DIR)/test_lsh_index.exe
LSH_INDEX_FAILURE_EXE := $(TEST_BIN_DIR)/test_lsh_index_failure.exe
CANDIDATE_TEST_EXE := $(TEST_BIN_DIR)/test_candidates.exe
CANDIDATE_FAILURE_EXE := $(TEST_BIN_DIR)/test_candidates_failure.exe
COSINE_TEST_EXE := $(TEST_BIN_DIR)/test_cosine.exe
COSINE_INDEX_EXE := $(TEST_BIN_DIR)/test_cosine_index.exe
SEARCH_LSH_EXE := $(TEST_BIN_DIR)/test_search_lsh.exe
SEARCH_LSH_FAILURE_EXE := $(TEST_BIN_DIR)/test_search_lsh_failure.exe
SEARCH_EXACT_EXE := $(TEST_BIN_DIR)/test_search_exact.exe
SEARCH_EXACT_FAILURE_EXE := $(TEST_BIN_DIR)/test_search_exact_failure.exe
PAIR_TEST_EXE := $(TEST_BIN_DIR)/test_co_bucket_pairs.exe
PAIR_FAILURE_EXE := $(TEST_BIN_DIR)/test_co_bucket_pairs_failure.exe
GROUP_TEST_EXE := $(TEST_BIN_DIR)/test_predicted_components.exe
GROUP_FAILURE_EXE := $(TEST_BIN_DIR)/test_predicted_components_failure.exe
RAW_GROUP_EXE := $(TEST_BIN_DIR)/test_raw_group.exe
RAW_GROUP_FAILURE_EXE := $(TEST_BIN_DIR)/test_raw_group_failure.exe
ENGINE_INTEGRATION_EXE := $(TEST_BIN_DIR)/test_engine_integration.exe
EXPORT_ROUNDTRIP_EXE := $(TEST_BIN_DIR)/test_gallery_export_roundtrip.exe
REAL_IMPORT_EXE := $(TEST_BIN_DIR)/check_real_gallery_import.exe
WORKER_EXE := sfr_worker.exe
WORKER_GROUP_FAILURE_EXE := $(TEST_BIN_DIR)/test_worker_group_failure.exe
SEARCH_REQUEST_TEST_EXE := $(TEST_BIN_DIR)/test_search_request.exe
RESPONSE_TEST_EXE := $(TEST_BIN_DIR)/test_response_protocol.exe
SEARCH_EXECUTOR_EXE := $(TEST_BIN_DIR)/test_search_executor.exe
EVAL_OUTPUT_TEST_EXE := $(TEST_BIN_DIR)/test_evaluation_output.exe

TEST_EXES := $(SMOKE_EXE) $(DA_TEST_EXE) $(DA_DEFAULT_EXE) $(HASH_TEST_EXE) $(HASH_DEFAULT_EXE) $(HEAP_TEST_EXE) $(HEAP_DEFAULT_EXE) $(UF_TEST_EXE) $(UF_DEFAULT_EXE) $(RECORD_TEST_EXE) $(IMPORT_TEST_EXE) $(IMPORT_FAILURE_EXE) $(LSH_SIGNATURE_EXE) $(LSH_FAILURE_EXE) $(LSH_INDEX_EXE) $(LSH_INDEX_FAILURE_EXE) $(CANDIDATE_TEST_EXE) $(CANDIDATE_FAILURE_EXE) $(COSINE_TEST_EXE) $(COSINE_INDEX_EXE) $(SEARCH_LSH_EXE) $(SEARCH_LSH_FAILURE_EXE) $(SEARCH_EXACT_EXE) $(SEARCH_EXACT_FAILURE_EXE) $(PAIR_TEST_EXE) $(PAIR_FAILURE_EXE) $(GROUP_TEST_EXE) $(GROUP_FAILURE_EXE) $(RAW_GROUP_EXE) $(RAW_GROUP_FAILURE_EXE) $(ENGINE_INTEGRATION_EXE) $(EXPORT_ROUNDTRIP_EXE) $(REAL_IMPORT_EXE) $(WORKER_GROUP_FAILURE_EXE) $(SEARCH_REQUEST_TEST_EXE) $(RESPONSE_TEST_EXE) $(SEARCH_EXECUTOR_EXE) $(EVAL_OUTPUT_TEST_EXE)

$(TEST_EXES): | $(TEST_BIN_DIR)

$(TEST_BIN_DIR):
	if not exist "$(subst /,\,$(TEST_BIN_DIR))" mkdir "$(subst /,\,$(TEST_BIN_DIR))"

.PHONY: smoke test-dynamic-array test-hash-table test-max-heap test-union-find test-gallery-record test-gallery-import test-lsh-signature test-lsh-index test-candidates test-cosine test-search-lsh test-search-exact test-co-bucket-pairs test-predicted-components test-raw-group test-engine-integration test-search-request test-response-protocol test-search-executor test-evaluation-output build-gallery-export-roundtrip build-real-gallery-import build-worker build-worker-group-failure

test-evaluation-output: $(EVAL_OUTPUT_TEST_EXE)
	.\$(EVAL_OUTPUT_TEST_EXE)

$(EVAL_OUTPUT_TEST_EXE): tests/test_evaluation_output.cpp cpp/evaluation_output.cpp cpp/evaluation_output.hpp cpp/gallery_storage.hpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) tests/test_evaluation_output.cpp cpp/evaluation_output.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

test-search-executor: $(SEARCH_EXECUTOR_EXE)
	.\$(SEARCH_EXECUTOR_EXE)

$(SEARCH_EXECUTOR_EXE): tests/test_search_executor.cpp cpp/search_executor.cpp cpp/search_executor.hpp cpp/response_protocol.cpp cpp/raw_group.cpp cpp/predicted_components.cpp cpp/co_bucket_pairs.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) tests/test_search_executor.cpp cpp/search_executor.cpp cpp/response_protocol.cpp cpp/raw_group.cpp cpp/predicted_components.cpp cpp/co_bucket_pairs.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

test-response-protocol: $(RESPONSE_TEST_EXE)
	.\$(RESPONSE_TEST_EXE)

$(RESPONSE_TEST_EXE): tests/test_response_protocol.cpp cpp/response_protocol.cpp cpp/response_protocol.hpp cpp/raw_group.hpp cpp/search_request.hpp cpp/search.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp
	$(CXX) $(CXXFLAGS) tests/test_response_protocol.cpp cpp/response_protocol.cpp -o $@

test-search-request: $(SEARCH_REQUEST_TEST_EXE)
	.\$(SEARCH_REQUEST_TEST_EXE)

$(SEARCH_REQUEST_TEST_EXE): tests/test_search_request.cpp cpp/search_request.cpp cpp/search_request.hpp cpp/cosine.cpp cpp/cosine.hpp cpp/gallery_record.hpp
	$(CXX) $(CXXFLAGS) tests/test_search_request.cpp cpp/search_request.cpp cpp/cosine.cpp -o $@

build-worker-group-failure: $(WORKER_GROUP_FAILURE_EXE)

$(WORKER_GROUP_FAILURE_EXE): cpp/worker_main.cpp tests/worker_group_failure_stub.cpp cpp/gallery_import.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp cpp/search_request.cpp cpp/search_executor.cpp cpp/response_protocol.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/raw_group.cpp cpp/evaluation_output.cpp
	$(CXX) $(CXXFLAGS) cpp/worker_main.cpp tests/worker_group_failure_stub.cpp cpp/gallery_import.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp cpp/search_request.cpp cpp/search_executor.cpp cpp/response_protocol.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/raw_group.cpp cpp/evaluation_output.cpp -o $@

build-worker: $(WORKER_EXE)

$(WORKER_EXE): cpp/worker_main.cpp cpp/gallery_import.cpp cpp/gallery_import.hpp cpp/lsh_index.cpp cpp/lsh_index.hpp cpp/lsh_signature.cpp cpp/lsh_signature.hpp cpp/cosine.cpp cpp/cosine.hpp cpp/co_bucket_pairs.cpp cpp/co_bucket_pairs.hpp cpp/predicted_components.cpp cpp/predicted_components.hpp cpp/search_request.cpp cpp/search_executor.cpp cpp/response_protocol.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/raw_group.cpp cpp/evaluation_output.cpp cpp/evaluation_output.hpp cpp/gallery_storage.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp templates/union_find.hpp
	$(CXX) $(CXXFLAGS) cpp/worker_main.cpp cpp/gallery_import.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp cpp/co_bucket_pairs.cpp cpp/predicted_components.cpp cpp/search_request.cpp cpp/search_executor.cpp cpp/response_protocol.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/raw_group.cpp cpp/evaluation_output.cpp -o $@

build-real-gallery-import: $(REAL_IMPORT_EXE)

$(REAL_IMPORT_EXE): tests/check_real_gallery_import.cpp cpp/gallery_import.cpp cpp/gallery_import.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp
	$(CXX) $(CXXFLAGS) tests/check_real_gallery_import.cpp cpp/gallery_import.cpp -o $@

build-gallery-export-roundtrip: $(EXPORT_ROUNDTRIP_EXE)

$(EXPORT_ROUNDTRIP_EXE): tests/test_gallery_export_roundtrip.cpp cpp/gallery_import.cpp cpp/gallery_import.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp
	$(CXX) $(CXXFLAGS) tests/test_gallery_export_roundtrip.cpp cpp/gallery_import.cpp -o $@
smoke: $(SMOKE_EXE)
	.\$(SMOKE_EXE)

test-dynamic-array: $(DA_TEST_EXE) $(DA_DEFAULT_EXE)
	.\$(DA_TEST_EXE)
	.\$(DA_DEFAULT_EXE)

test-hash-table: $(HASH_TEST_EXE) $(HASH_DEFAULT_EXE)
	.\$(HASH_TEST_EXE)
	.\$(HASH_DEFAULT_EXE)

test-max-heap: $(HEAP_TEST_EXE) $(HEAP_DEFAULT_EXE)
	.\$(HEAP_TEST_EXE)
	.\$(HEAP_DEFAULT_EXE)

test-union-find: $(UF_TEST_EXE) $(UF_DEFAULT_EXE)
	.\$(UF_TEST_EXE)
	.\$(UF_DEFAULT_EXE)

test-gallery-record: $(RECORD_TEST_EXE)
	.\$(RECORD_TEST_EXE)

test-gallery-import: $(IMPORT_TEST_EXE) $(IMPORT_FAILURE_EXE)
	.\$(IMPORT_TEST_EXE)
	.\$(IMPORT_FAILURE_EXE)

test-lsh-signature: $(LSH_SIGNATURE_EXE) $(LSH_FAILURE_EXE)
	.\$(LSH_SIGNATURE_EXE)
	.\$(LSH_FAILURE_EXE)

test-lsh-index: $(LSH_INDEX_EXE) $(LSH_INDEX_FAILURE_EXE)
	.\$(LSH_INDEX_EXE)
	.\$(LSH_INDEX_FAILURE_EXE)

test-candidates: $(CANDIDATE_TEST_EXE) $(CANDIDATE_FAILURE_EXE)
	.\$(CANDIDATE_TEST_EXE)
	.\$(CANDIDATE_FAILURE_EXE)

test-cosine: $(COSINE_TEST_EXE) $(COSINE_INDEX_EXE)
	.\$(COSINE_TEST_EXE)
	.\$(COSINE_INDEX_EXE)

test-search-lsh: $(SEARCH_LSH_EXE) $(SEARCH_LSH_FAILURE_EXE)
	.\$(SEARCH_LSH_EXE)
	.\$(SEARCH_LSH_FAILURE_EXE)

test-search-exact: $(SEARCH_EXACT_EXE) $(SEARCH_EXACT_FAILURE_EXE)
	.\$(SEARCH_EXACT_EXE)
	.\$(SEARCH_EXACT_FAILURE_EXE)

test-co-bucket-pairs: $(PAIR_TEST_EXE) $(PAIR_FAILURE_EXE)
	.\$(PAIR_TEST_EXE)
	.\$(PAIR_FAILURE_EXE)

test-predicted-components: $(GROUP_TEST_EXE) $(GROUP_FAILURE_EXE)
	.\$(GROUP_TEST_EXE)
	.\$(GROUP_FAILURE_EXE)

test-raw-group: $(RAW_GROUP_EXE) $(RAW_GROUP_FAILURE_EXE)
	.\$(RAW_GROUP_EXE)
	.\$(RAW_GROUP_FAILURE_EXE)

test-engine-integration: $(ENGINE_INTEGRATION_EXE)
	.\$(ENGINE_INTEGRATION_EXE)

$(ENGINE_INTEGRATION_EXE): tests/test_engine_integration.cpp cpp/gallery_import.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/candidate_collector.cpp cpp/cosine.cpp cpp/search.cpp cpp/co_bucket_pairs.cpp cpp/predicted_components.cpp cpp/raw_group.cpp
	$(CXX) $(CXXFLAGS) tests/test_engine_integration.cpp cpp/gallery_import.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/candidate_collector.cpp cpp/cosine.cpp cpp/search.cpp cpp/co_bucket_pairs.cpp cpp/predicted_components.cpp cpp/raw_group.cpp -o $@

$(RAW_GROUP_EXE): tests/test_raw_group.cpp cpp/raw_group.cpp cpp/raw_group.hpp cpp/predicted_components.cpp cpp/co_bucket_pairs.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) -DSFR_LSH_TEST_ACCESS -DSFR_GROUP_TEST_ACCESS tests/test_raw_group.cpp cpp/raw_group.cpp cpp/predicted_components.cpp cpp/co_bucket_pairs.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(RAW_GROUP_FAILURE_EXE): tests/test_raw_group_failure.cpp cpp/raw_group.cpp cpp/raw_group.hpp cpp/predicted_components.cpp cpp/co_bucket_pairs.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) tests/test_raw_group_failure.cpp cpp/predicted_components.cpp cpp/co_bucket_pairs.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(GROUP_TEST_EXE): tests/test_predicted_components.cpp cpp/predicted_components.cpp cpp/predicted_components.hpp cpp/co_bucket_pairs.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) -DSFR_LSH_TEST_ACCESS tests/test_predicted_components.cpp cpp/predicted_components.cpp cpp/co_bucket_pairs.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(GROUP_FAILURE_EXE): tests/test_predicted_components_failure.cpp cpp/predicted_components.cpp cpp/predicted_components.hpp cpp/co_bucket_pairs.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) tests/test_predicted_components_failure.cpp cpp/co_bucket_pairs.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(PAIR_TEST_EXE): tests/test_co_bucket_pairs.cpp cpp/co_bucket_pairs.cpp cpp/co_bucket_pairs.hpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) -DSFR_LSH_TEST_ACCESS tests/test_co_bucket_pairs.cpp cpp/co_bucket_pairs.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(PAIR_FAILURE_EXE): tests/test_co_bucket_pairs_failure.cpp cpp/co_bucket_pairs.cpp cpp/co_bucket_pairs.hpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) tests/test_co_bucket_pairs_failure.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(SEARCH_EXACT_EXE): tests/test_search_exact.cpp cpp/search.cpp cpp/search.hpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) -DSFR_LSH_TEST_ACCESS tests/test_search_exact.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(SEARCH_EXACT_FAILURE_EXE): tests/test_search_exact_failure.cpp cpp/search.cpp cpp/search.hpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) tests/test_search_exact_failure.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(SEARCH_LSH_EXE): tests/test_search_lsh.cpp cpp/search.cpp cpp/search.hpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) -DSFR_LSH_TEST_ACCESS tests/test_search_lsh.cpp cpp/search.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(SEARCH_LSH_FAILURE_EXE): tests/test_search_lsh_failure.cpp cpp/search.cpp cpp/search.hpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp
	$(CXX) $(CXXFLAGS) tests/test_search_lsh_failure.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(COSINE_TEST_EXE): tests/test_cosine.cpp cpp/cosine.cpp cpp/cosine.hpp cpp/gallery_record.hpp
	$(CXX) $(CXXFLAGS) -DSFR_COS_TEST_ACCESS tests/test_cosine.cpp cpp/cosine.cpp -o $@

$(COSINE_INDEX_EXE): tests/test_cosine_index.cpp cpp/lsh_index.cpp cpp/lsh_index.hpp cpp/lsh_signature.cpp cpp/lsh_signature.hpp cpp/cosine.cpp cpp/cosine.hpp cpp/gallery_record.hpp
	$(CXX) $(CXXFLAGS) tests/test_cosine_index.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(SMOKE_EXE): cpp/toolchain_smoke.cpp
	$(CXX) $(CXXFLAGS) $< -o $@

$(DA_TEST_EXE): tests/test_dynamic_array.cpp templates/dynamic_array.hpp
	$(CXX) $(CXXFLAGS) $< -o $@

$(DA_DEFAULT_EXE): tests/test_dynamic_array_default.cpp templates/dynamic_array.hpp
	$(CXX) $(CXXFLAGS) $< -o $@

$(HASH_TEST_EXE): tests/test_hash_table.cpp templates/hash_table.hpp templates/dynamic_array.hpp
	$(CXX) $(CXXFLAGS) $< -o $@

$(HASH_DEFAULT_EXE): tests/test_hash_table_default.cpp templates/hash_table.hpp templates/dynamic_array.hpp
	$(CXX) $(CXXFLAGS) $< -o $@

$(HEAP_TEST_EXE): tests/test_max_heap.cpp templates/max_heap.hpp templates/dynamic_array.hpp
	$(CXX) $(CXXFLAGS) $< -o $@

$(HEAP_DEFAULT_EXE): tests/test_max_heap_default.cpp templates/max_heap.hpp templates/dynamic_array.hpp
	$(CXX) $(CXXFLAGS) $< -o $@

$(UF_TEST_EXE): tests/test_union_find.cpp templates/union_find.hpp templates/dynamic_array.hpp
	$(CXX) $(CXXFLAGS) $< -o $@

$(UF_DEFAULT_EXE): tests/test_union_find_default.cpp templates/union_find.hpp templates/dynamic_array.hpp
	$(CXX) $(CXXFLAGS) $< -o $@

$(RECORD_TEST_EXE): tests/test_gallery_record.cpp cpp/gallery_record.hpp cpp/gallery_storage.hpp templates/dynamic_array.hpp
	$(CXX) $(CXXFLAGS) $< -o $@

$(IMPORT_TEST_EXE): tests/test_gallery_import.cpp cpp/gallery_import.cpp cpp/gallery_import.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp
	$(CXX) $(CXXFLAGS) tests/test_gallery_import.cpp cpp/gallery_import.cpp -o $@

$(IMPORT_FAILURE_EXE): tests/test_gallery_import_failure.cpp cpp/gallery_import.cpp cpp/gallery_import.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp
	$(CXX) $(CXXFLAGS) tests/test_gallery_import_failure.cpp -o $@

$(LSH_SIGNATURE_EXE): tests/test_lsh_signature.cpp cpp/lsh_signature.cpp cpp/lsh_signature.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp
	$(CXX) $(CXXFLAGS) tests/test_lsh_signature.cpp cpp/lsh_signature.cpp -o $@

$(LSH_FAILURE_EXE): tests/test_lsh_signature_failure.cpp cpp/lsh_signature.cpp cpp/lsh_signature.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp
	$(CXX) $(CXXFLAGS) tests/test_lsh_signature_failure.cpp -o $@

$(LSH_INDEX_EXE): tests/test_lsh_index.cpp cpp/lsh_index.cpp cpp/lsh_index.hpp cpp/lsh_signature.cpp cpp/lsh_signature.hpp cpp/cosine.cpp cpp/cosine.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp
	$(CXX) $(CXXFLAGS) -DSFR_LSH_TEST_ACCESS tests/test_lsh_index.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(LSH_INDEX_FAILURE_EXE): tests/test_lsh_index_failure.cpp cpp/lsh_index.cpp cpp/lsh_index.hpp cpp/lsh_signature.cpp cpp/lsh_signature.hpp cpp/cosine.cpp cpp/cosine.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp
	$(CXX) $(CXXFLAGS) tests/test_lsh_index_failure.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(CANDIDATE_TEST_EXE): tests/test_candidates.cpp cpp/candidate_collector.cpp cpp/candidate_collector.hpp cpp/lsh_index.cpp cpp/lsh_index.hpp cpp/lsh_signature.cpp cpp/lsh_signature.hpp cpp/cosine.cpp cpp/cosine.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp
	$(CXX) $(CXXFLAGS) -DSFR_LSH_TEST_ACCESS -DSFR_CAND_TEST_ACCESS tests/test_candidates.cpp cpp/candidate_collector.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@

$(CANDIDATE_FAILURE_EXE): tests/test_candidates_failure.cpp cpp/candidate_collector.cpp cpp/candidate_collector.hpp cpp/lsh_index.cpp cpp/lsh_index.hpp cpp/lsh_signature.cpp cpp/lsh_signature.hpp cpp/cosine.cpp cpp/cosine.hpp cpp/gallery_record.hpp templates/dynamic_array.hpp templates/hash_table.hpp
	$(CXX) $(CXXFLAGS) tests/test_candidates_failure.cpp cpp/lsh_index.cpp cpp/lsh_signature.cpp cpp/cosine.cpp -o $@
