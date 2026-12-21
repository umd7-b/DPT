-- 1. Metadata ảnh
SELECT image_id,filename,source,width,height,person_id,dataset_version FROM Images WHERE image_id='cfd_final_00001';

-- 2. Bốn vector của ảnh
SELECT f.feature_name,v.feature_version,length(v.vector_data) AS payload_bytes FROM FeatureVectors v JOIN FeatureVersions f USING(feature_version) WHERE v.image_id='cfd_final_00001' ORDER BY f.feature_name;

-- 3. Kiểu và trạng thái
SELECT f.feature_name,v.dimension,v.dtype,v.status FROM FeatureVectors v JOIN FeatureVersions f USING(feature_version) WHERE v.image_id='cfd_final_00001' ORDER BY f.feature_name;

-- 4. Ảnh thiếu bộ đặc trưng
SELECT i.image_id,f.feature_name,coalesce(v.status,'absent_row') AS status,v.missing_reason FROM Images i CROSS JOIN FourFeatureVersionLocks l JOIN FeatureVersions f ON f.feature_version=l.feature_version LEFT JOIN FeatureVectors v ON v.image_id=i.image_id AND v.feature_version=l.feature_version WHERE v.image_id IS NULL OR v.status<>'valid' ORDER BY i.image_id,f.feature_name;

-- 5. Calibration bốn bộ
SELECT f.feature_name,k.median,c.epsilon FROM FourFeatureCalibrations x JOIN Calibrations c USING(calibration_id) JOIN CalibrationComponents k USING(calibration_id) JOIN FeatureVersions f USING(feature_version) WHERE x.calibration_id='FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs' ORDER BY f.feature_name;

-- 6. Lịch sử ảnh query
SELECT run_id,query_image_id,status,top_k,candidate_count FROM FourFeatureRuns WHERE query_image_id='cfd_final_00001' ORDER BY created_at,run_id;

-- 7. Top-5 fusion của run
SELECT x.rank,i.filename,x.D,x.score FROM FourFeatureResults x JOIN Images i ON i.image_id=x.image_id WHERE x.run_id='58e4aed0-260b-4963-99db-940e5cf3176a' AND x.mode='fusion' ORDER BY x.rank LIMIT 5;

-- 8. JOIN ảnh, kết quả và phiên bản
SELECT x.rank,i.image_id,i.source,k.kind,f.feature_version,k.weight FROM FourFeatureResults x JOIN Images i ON i.image_id=x.image_id JOIN FourFeatureRunComponents k ON k.run_id=x.run_id JOIN FeatureVersions f ON f.feature_version=k.feature_version WHERE x.run_id='58e4aed0-260b-4963-99db-940e5cf3176a' AND x.mode='fusion' AND x.rank=1 ORDER BY k.kind;