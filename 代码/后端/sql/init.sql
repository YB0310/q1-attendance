-- Q1 打卡信息处理系统 · MySQL 初始化脚本
-- 仅存计算结果与导入批次，不存放原始业务数据
CREATE DATABASE IF NOT EXISTS attendance_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE attendance_db;

DROP TABLE IF EXISTS attendance_result;
DROP TABLE IF EXISTS import_batch;

CREATE TABLE import_batch (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  batch_no VARCHAR(64) NOT NULL UNIQUE COMMENT '批次编号',
  emp_file VARCHAR(255) COMMENT '全员文件名',
  punch_file VARCHAR(255) COMMENT '打卡文件名',
  leave_file VARCHAR(255) COMMENT '请假文件名',
  trip_file VARCHAR(255) COMMENT '出差文件名',
  total_rows INT DEFAULT 0 COMMENT '判定记录数',
  am_missing INT DEFAULT 0 COMMENT '上午缺卡数',
  pm_missing INT DEFAULT 0 COMMENT '下午缺卡数',
  branch_count INT DEFAULT 0 COMMENT '分公司数',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE attendance_result (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  batch_id BIGINT NOT NULL COMMENT '导入批次ID',
  branch VARCHAR(64) NOT NULL COMMENT '分公司',
  emp_id VARCHAR(64) NOT NULL COMMENT '员工ID',
  stat_date DATE NOT NULL COMMENT '日期',
  am_missing VARCHAR(8) NOT NULL COMMENT '上午是否缺卡(是/否)',
  pm_missing VARCHAR(8) NOT NULL COMMENT '下午是否缺卡(是/否)',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_batch (batch_id),
  INDEX idx_branch_date (branch, stat_date),
  INDEX idx_emp (emp_id),
  CONSTRAINT fk_result_batch FOREIGN KEY (batch_id) REFERENCES import_batch(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
