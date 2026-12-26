-- Hereditary Cancer Variant Browser
-- Database schema
-- Run in an empty project database selected by the caller.
-- -----------------------------------------------------
-- Genes
-- -----------------------------------------------------

CREATE TABLE clinvar_genes (
    gene_id INT AUTO_INCREMENT PRIMARY KEY,
    gene_symbol VARCHAR(20) NOT NULL UNIQUE,
    gene_name VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- -----------------------------------------------------
-- Variants
-- One row per ClinVar variant.
-- -----------------------------------------------------

CREATE TABLE clinvar_variants (
    variant_id INT AUTO_INCREMENT PRIMARY KEY,

    clinvar_variation_id BIGINT NOT NULL UNIQUE,
    allele_id BIGINT,

    variant_name VARCHAR(1000),
    hgvs VARCHAR(1000),
    rsid VARCHAR(50),

    variant_type VARCHAR(100),

    assembly VARCHAR(20) NOT NULL,
    chromosome VARCHAR(20),
    start_position BIGINT,
    end_position BIGINT,

    reference_allele TEXT,
    alternate_allele TEXT,

    clinical_significance VARCHAR(255),
    review_status VARCHAR(255),
    review_stars TINYINT,

    last_evaluated VARCHAR(50),

    INDEX idx_clinvar_id (clinvar_variation_id),
    INDEX idx_rsid (rsid),
    INDEX idx_variant_type (variant_type),
    INDEX idx_clinical_significance (clinical_significance),
    INDEX idx_review_status (review_status),
    INDEX idx_chromosome (chromosome)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- -----------------------------------------------------
-- Variant-Gene relationship
-- A variant may be associated with more than one gene.
-- -----------------------------------------------------

CREATE TABLE clinvar_variant_genes (
    variant_id INT NOT NULL,
    gene_id INT NOT NULL,

    PRIMARY KEY (variant_id, gene_id),

    FOREIGN KEY (variant_id)
        REFERENCES clinvar_variants(variant_id)
        ON DELETE CASCADE,

    FOREIGN KEY (gene_id)
        REFERENCES clinvar_genes(gene_id)
        ON DELETE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- -----------------------------------------------------
-- Conditions
-- One condition may be linked to many variants.
-- -----------------------------------------------------

CREATE TABLE clinvar_conditions (
    condition_id INT AUTO_INCREMENT PRIMARY KEY,
    condition_name TEXT NOT NULL,
    condition_identifier TEXT,

    INDEX idx_condition_name (condition_name(255))

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- -----------------------------------------------------
-- Variant-Condition relationship
-- Implements the many-to-many relationship.
-- -----------------------------------------------------

CREATE TABLE clinvar_variant_conditions (
    variant_id INT NOT NULL,
    condition_id INT NOT NULL,

    PRIMARY KEY (variant_id, condition_id),

    FOREIGN KEY (variant_id)
        REFERENCES clinvar_variants(variant_id)
        ON DELETE CASCADE,

    FOREIGN KEY (condition_id)
        REFERENCES clinvar_conditions(condition_id)
        ON DELETE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- -----------------------------------------------------
-- Individual ClinVar interpretations
-- Allows conflicting interpretations from different
-- submitters to be represented separately.
-- -----------------------------------------------------

CREATE TABLE clinvar_interpretations (
    interpretation_id INT AUTO_INCREMENT PRIMARY KEY,

    variant_id INT NOT NULL,
    condition_id INT,

    scv_accession VARCHAR(50),
    submitter VARCHAR(500),

    clinical_significance VARCHAR(255),
    review_status VARCHAR(255),
    last_evaluated VARCHAR(50),

    FOREIGN KEY (variant_id)
        REFERENCES clinvar_variants(variant_id)
        ON DELETE CASCADE,

    FOREIGN KEY (condition_id)
        REFERENCES clinvar_conditions(condition_id)
        ON DELETE SET NULL,

    INDEX idx_scv (scv_accession),
    INDEX idx_interpretation_significance (clinical_significance)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
