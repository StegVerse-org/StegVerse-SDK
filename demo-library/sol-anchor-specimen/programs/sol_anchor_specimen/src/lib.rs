use anchor_lang::prelude::*;
use solana_sha256_hasher::hashv;

declare_id!("AFWXNyDxUVeNjBeCg4JvtoyketFR5Z4wAEWFeFstHDuN");

/// The one key permitted to initialize the head account: the
/// specimen deployer, derived in the group's own test and
/// validate script from a fixed published test seed (bytes
/// [7;32]; specimen-only key, holds nothing, controls nothing
/// beyond this specimen's initialization). Round 3 finding
/// R3-14: initialize was first-caller-wins, so whoever called
/// first became the authority.
pub const DESIGNATED_INITIALIZER: Pubkey =
    pubkey!("GmaDrppBC7P5ARKV8g3djiwP89vz1jLK23V2GBjuAEGB");

#[program]
pub mod sol_anchor_specimen {
    use super::*;

    pub fn initialize(
        ctx: Context<Initialize>,
        seq: u64,
        head: [u8; 32],
        successor_commitment: [u8; 32],
        migration_key_hash: [u8; 32],
        min_commit_age: u64,
        commit_expiry: u64,
    ) -> Result<()> {
        require!(
            ctx.accounts.authority.key() == DESIGNATED_INITIALIZER,
            HeadError::UnauthorizedInitializer
        );
        require!(
            successor_commitment != [0u8; 32],
            HeadError::ZeroValue
        );
        require!(migration_key_hash != [0u8; 32], HeadError::ZeroValue);
        require!(commit_expiry > min_commit_age, HeadError::ZeroValue);
        let state = &mut ctx.accounts.head_account;
        state.seq = seq;
        state.head = head;
        state.authority = ctx.accounts.authority.key();
        state.successor_commitment = successor_commitment;
        state.migration_key_hash = migration_key_hash;
        state.pending_commit = [0u8; 32];
        state.pending_sig_hash = [0u8; 32];
        state.pending_new_authority = Pubkey::default();
        state.pending_commit_slot = 0;
        state.min_commit_age = min_commit_age;
        state.commit_expiry = commit_expiry;
        state.rotations = 0;
        state.migrated_by_successor = false;
        Ok(())
    }

    /// Advance the head. The new head is DERIVED here from the
    /// record bytes presented; no caller-supplied hash is
    /// accepted (round 3, sdk_provenance).
    pub fn advance(ctx: Context<Advance>, record: Vec<u8>) -> Result<()> {
        require!(!record.is_empty(), HeadError::EmptyRecord);
        let state = &mut ctx.accounts.head_account;
        state.seq = state.seq.checked_add(1).unwrap();
        state.head = hashv(&[&record]).to_bytes();
        Ok(())
    }

    /// The standing authority hands the role to a new key, on
    /// the record: the rotation is counted in the account
    /// itself, and it voids any staged migration commit (the
    /// commit binds the rotation count).
    pub fn rotate_authority(
        ctx: Context<Advance>,
        new_authority: Pubkey,
    ) -> Result<()> {
        require!(new_authority != Pubkey::default(), HeadError::ZeroValue);
        let state = &mut ctx.accounts.head_account;
        state.authority = new_authority;
        state.rotations = state.rotations.checked_add(1).unwrap();
        Ok(())
    }

    /// Stage one specific migration (v4, cure round 3). While a
    /// commit is pending it cannot be overwritten by anyone. The
    /// commitment is SHA-256 over, in order: the migration
    /// secret, the new authority, the next successor commitment,
    /// the next migration key hash, the SHA-256 of the
    /// successor's SLH-DSA signature over the designation
    /// statement (PQ MIGRATION RULE 03), this head account's
    /// key, and the rotation count as u64 little-endian. The
    /// commit records its slot; a reveal counts only after a
    /// minimum commit age, and an expired commit may be cleared
    /// by anyone (clearing exposes nothing, moves nothing).
    pub fn commit_migration(
        ctx: Context<MigrateBySuccessor>,
        commit: [u8; 32],
        sig_hash: [u8; 32],
        new_authority: Pubkey,
    ) -> Result<()> {
        let state = &mut ctx.accounts.head_account;
        require!(commit != [0u8; 32], HeadError::EmptyCommit);
        require!(sig_hash != [0u8; 32], HeadError::ZeroValue);
        require!(
            state.pending_commit == [0u8; 32],
            HeadError::MigrationAlreadyStaged
        );
        state.pending_commit = commit;
        state.pending_sig_hash = sig_hash;
        state.pending_new_authority = new_authority;
        state.pending_commit_slot = Clock::get()?.slot;
        Ok(())
    }

    pub fn clear_expired_commit(ctx: Context<MigrateBySuccessor>) -> Result<()> {
        let state = &mut ctx.accounts.head_account;
        require!(
            state.pending_commit != [0u8; 32],
            HeadError::NoMigrationStaged
        );
        let now = Clock::get()?.slot;
        require!(
            now > state.pending_commit_slot + state.commit_expiry,
            HeadError::CommitNotExpired
        );
        state.pending_commit = [0u8; 32];
        state.pending_sig_hash = [0u8; 32];
        state.pending_new_authority = Pubkey::default();
        state.pending_commit_slot = 0;
        Ok(())
    }

    /// The break-glass path, v4. v2 accepted presentation of the
    /// successor PUBLIC key as proof (round 2, R2-01: void). v3
    /// gated on a one-time secret in a commit anyone could
    /// overwrite and whose reveal an observer could race
    /// (round 3, R3-01: cured here). The reveal must present:
    /// the sealed secret (hash bound at initialize), the
    /// successor public key (hash bound by the successor
    /// commitment), and the successor's SLH-DSA signature
    /// (hash bound by the staged commit) — after the minimum
    /// commit age. An observer of the reveal gains nothing:
    /// the signature names the staged authority, the commit
    /// cannot be replaced, and a verbatim copy migrates to the
    /// staged authority, not the observer's. Both commitments
    /// rotate, so the secret is dead after one migration.
    pub fn migrate_by_successor(
        ctx: Context<MigrateBySuccessor>,
        migration_secret: [u8; 32],
        next_successor_commitment: [u8; 32],
        next_migration_key_hash: [u8; 32],
        successor_pubkey: [u8; 32],
        successor_signature: Vec<u8>,
    ) -> Result<()> {
        let head_key = ctx.accounts.head_account.key();
        let state = &mut ctx.accounts.head_account;
        require!(
            next_successor_commitment != [0u8; 32],
            HeadError::ZeroValue
        );
        require!(next_migration_key_hash != [0u8; 32], HeadError::ZeroValue);
        require!(
            state.pending_commit != [0u8; 32],
            HeadError::NoMigrationStaged
        );
        let now = Clock::get()?.slot;
        require!(
            now >= state.pending_commit_slot + state.min_commit_age,
            HeadError::CommitTooYoung
        );
        require!(
            hashv(&[&migration_secret]).to_bytes() == state.migration_key_hash,
            HeadError::MigrationSecretMismatch
        );
        require!(
            hashv(&[&successor_pubkey]).to_bytes() == state.successor_commitment,
            HeadError::SuccessorPubkeyMismatch
        );
        require!(
            hashv(&[&successor_signature]).to_bytes() == state.pending_sig_hash,
            HeadError::SignatureHashMismatch
        );
        let new_authority = state.pending_new_authority;
        let rotations = state.rotations;
        let pending_commit = state.pending_commit;
        let sig_hash = state.pending_sig_hash;
        let expect = hashv(&[
            &migration_secret,
            new_authority.as_ref(),
            &next_successor_commitment,
            &next_migration_key_hash,
            &sig_hash,
            head_key.as_ref(),
            &rotations.to_le_bytes(),
        ])
        .to_bytes();
        require!(expect == pending_commit, HeadError::CommitMismatch);
        state.authority = new_authority;
        state.successor_commitment = next_successor_commitment;
        state.migration_key_hash = next_migration_key_hash;
        state.pending_commit = [0u8; 32];
        state.pending_sig_hash = [0u8; 32];
        state.pending_new_authority = Pubkey::default();
        state.pending_commit_slot = 0;
        state.rotations = state.rotations.checked_add(1).unwrap();
        state.migrated_by_successor = true;
        Ok(())
    }
}

#[derive(Accounts)]
pub struct Initialize<'info> {
    #[account(init, payer = authority, space = 8 + 281, seeds = [b"head"], bump)]
    pub head_account: Account<'info, ChainHead>,
    #[account(mut)]
    pub authority: Signer<'info>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct Advance<'info> {
    #[account(mut, seeds = [b"head"], bump, has_one = authority)]
    pub head_account: Account<'info, ChainHead>,
    pub authority: Signer<'info>,
}

#[derive(Accounts)]
pub struct MigrateBySuccessor<'info> {
    #[account(mut, seeds = [b"head"], bump)]
    pub head_account: Account<'info, ChainHead>,
    pub caller: Signer<'info>,
}

#[account]
pub struct ChainHead {
    pub seq: u64,
    pub head: [u8; 32],
    pub authority: Pubkey,
    pub successor_commitment: [u8; 32],
    pub migration_key_hash: [u8; 32],
    pub pending_commit: [u8; 32],
    pub pending_sig_hash: [u8; 32],
    pub pending_new_authority: Pubkey,
    pub pending_commit_slot: u64,
    pub min_commit_age: u64,
    pub commit_expiry: u64,
    pub rotations: u64,
    pub migrated_by_successor: bool,
}

#[error_code]
pub enum HeadError {
    #[msg("Previous head does not match")]
    PreviousHeadMismatch,
    #[msg("Migration secret does not hash to the migration key hash")]
    MigrationSecretMismatch,
    #[msg("No migration is staged")]
    NoMigrationStaged,
    #[msg("Reveal does not match the staged commitment")]
    CommitMismatch,
    #[msg("Commitment must not be empty")]
    EmptyCommit,
    #[msg("Commit is younger than the minimum commit age")]
    CommitTooYoung,
    #[msg("A migration is already staged")]
    MigrationAlreadyStaged,
    #[msg("Commit has not expired")]
    CommitNotExpired,
    #[msg("Successor public key does not hash to the successor commitment")]
    SuccessorPubkeyMismatch,
    #[msg("Signature does not hash to the staged signature hash")]
    SignatureHashMismatch,
    #[msg("Zero values cannot bind a migration or an authority")]
    ZeroValue,
    #[msg("Only the designated initializer may initialize the head")]
    UnauthorizedInitializer,
    #[msg("Record must not be empty")]
    EmptyRecord,
}
