# References and Source Provenance

These are candidate references previously discussed or directly relevant to the project. Verify the exact version/page used and cite the source in the final report. Listing a reference does not imply that a particular model or library has been selected.

1. Liu, Z., Luo, P., Wang, X., & Tang, X. (2015). *Deep Learning Face Attributes in the Wild*. ICCV. CelebA project: https://mmlab.ie.cuhk.edu.hk/projects/CelebA.html. The official page lists identity annotations separately, states identities are released upon research request, and sets non-commercial research/redistribution conditions; verify the precise terms for the slice being used.
2. Schroff, F., Kalenichenko, D., & Philbin, J. (2015). *FaceNet: A Unified Embedding for Face Recognition and Clustering*. CVPR. https://arxiv.org/abs/1503.03832
3. dlib, face recognition example and 128-dimensional face descriptors: http://dlib.net/dnn_face_recognition_ex.cpp.html (verify the exact pretrained model and license before use).
4. Charikar, M. S. (2002). *Similarity Estimation Techniques from Rounding Algorithms*. STOC. https://doi.org/10.1145/509907.509965. Primary reference for random-hyperplane hashing for cosine similarity.
5. Kulis, B. & Grauman, K. (2012). *Kernelized Locality-Sensitive Hashing*. IEEE TPAMI. https://people.bu.edu/bkulis/pubs/klsh_pami.pdf. Section 3 reviews cosine similarity random-hyperplane hashing and the sign/collision probability.
6. Pinecone, *Locality-Sensitive Hashing with Random Projection*: https://www.pinecone.io/learn/series/faiss/locality-sensitive-hashing-random-projection/ (educational overview; verify formulas against primary literature).
7. Python documentation, `subprocess`: https://docs.python.org/3/library/subprocess.html
8. FastAPI documentation, request files: https://fastapi.tiangolo.com/tutorial/request-files/ (only relevant if FastAPI is approved).
9. pybind11 documentation: https://pybind11.readthedocs.io/ (alternative bridge only; not selected).

Add the exact model card/repository, package version, detector/alignment documentation, dataset subset source, C++ compiler documentation and any additional sources actually used. Do not cite sources that were not consulted.


## Specific Kaggle download source

- Kaggle dataset page supplied by the user: https://www.kaggle.com/datasets/jessicali9530/celeba-dataset (the signed download URL identified storage resource/version `29561/37705`; do not store its temporary signed query string in repository history). Public Kaggle listings for this release identify the aligned images and attribute, bounding-box, landmark and evaluation-partition files. Verify the actual local archive before deciding which files it contains.
- Official CelebA project/terms/identity annotation page: https://mmlab.ie.cuhk.edu.hk/projects/CelebA.html .
