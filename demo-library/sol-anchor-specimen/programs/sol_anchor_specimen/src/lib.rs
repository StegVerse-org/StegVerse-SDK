use anchor_lang::prelude::*;
use solana_sha256_hasher::hashv;

declare_id!("AFWXNyDxUVeNjBeCg4JvtoyketFR5Z4wAEWFeFstHDuN");

#[program]
pub mod sol_anchor_specimen {
    use super::*;

    pub fn initialize(
        ctx: Context<Initialize>,
        seq: u64,
        head: [u8; 32],
        successor_commitment: [u8; 32],
        migration_key_hash: [u8; 32],
    ) -> Result<()> {
        let state = &mut ctx.accounts.head_account;
        state.seq = seq;
        state.head = head;
        state.authority = ctx.accounts.authority.key();
        state.successor_commitment = successor_commitment;
        state.migration_key_hash = migration_key_hash;
        state.pending_commit = [0u8; 32];
        state.pending_new_authority = Pubkey::default();
        state.rotations = 0;
        state.migrated_by_successor = false;
        Ok(())
    }

    pub fn advance(ctx: Context<Advance>, seq: u64, prev: [u8; 32], head: [u8; 32]) -> Result<()> {
        let state = &mut ctx.accounts.head_account;
        require!(
            state.seq.checked_add(1) == Some(seq),
            HeadError::InvalidSequence
        );
        require!(prev == state.head, HeadError::PreviousHeadMismatch);
        state.seq = seq;
        state.head = head;
        Ok(())
    }

    /// The standing authority hands the role to a new key, on the
    /// record: the rotation is counted in the account itself.
    pub fn rotate_authority(
        ctx: Context<Advance>,
        new_authority: Pubkey,
    ) -> Result<()> {
        let state = &mut ctx.accounts.head_account;
        state.authority = new_authority;
        state.rotations = state.rotations.checked_add(1).unwrap();
        Ok(())
    }

    /// Stage one specific migration (v3, cure round 2). Anyone
    /// may stage; only the holder of the migration secret can
    /// complete it, and only with exactly the staged terms. The
    /// commitment is SHA-256 over, in order: the migration
    /// secret, the new authority, the next successor commitment,
    /// the next migration key hash, this head account's key, and
    /// the current rotation count as u64 little-endian.
    pub fn commit_migration(
        ctx: Context<MigrateBySuccessor>,
        commit: [u8; 32],
        new_authority: Pubkey,
    ) -> Result<()> {
        let state = &mut ctx.accounts.head_account;
        require!(commit != [0u8; 32], HeadError::EmptyCommit);
        state.pending_commit = commit;
        state.pending_new_authority = new_authority;
        Ok(())
    }

    /// The break-glass path, v3. v2 accepted presentation of the
    /// successor PUBLIC key — a published value — as proof, and
    /// assessment round 2 (finding R2-01) showed anyone could
    /// present it and name their own authority. Under PQ
    /// MIGRATION RULE 02 a migration must prove possession of a
    /// secret: this instruction requires the sealed one-time
    /// migration secret (its SHA-256 is bound at initialize as
    /// migration_key_hash) AND a reveal matching the staged
    /// commitment, then rotates BOTH commitments so the same
    /// secret can never migrate twice. Presenting the public key
    /// opens nothing: no instruction accepts it.
    pub fn migrate_by_successor(
        ctx: Context<MigrateBySuccessor>,
        migration_secret: [u8; 32],
        next_successor_commitment: [u8; 32],
        next_migration_key_hash: [u8; 32],
    ) -> Result<()> {
        let head_key = ctx.accounts.head_account.key();
        let state = &mut ctx.accounts.head_account;
        require!(
            state.pending_commit != [0u8; 32],
            HeadError::NoMigrationStaged
        );
        require!(
            hashv(&[&migration_secret]).to_bytes() == state.migration_key_hash,
            HeadError::MigrationSecretMismatch
        );
        let new_authority = state.pending_new_authority;
        let rotations = state.rotations;
        let pending_commit = state.pending_commit;
        let expect = hashv(&[
            &migration_secret,
            new_authority.as_ref(),
            &next_successor_commitment,
            &next_migration_key_hash,
            head_key.as_ref(),
            &rotations.to_le_bytes(),
        ])
        .to_bytes();
        require!(expect == pending_commit, HeadError::CommitMismatch);
        state.authority = new_authority;
        state.successor_commitment = next_successor_commitment;
        state.migration_key_hash = next_migration_key_hash;
        state.pending_commit = [0u8; 32];
        state.pending_new_authority = Pubkey::default();
        state.rotations = state.rotations.checked_add(1).unwrap();
        state.migrated_by_successor = true;
        Ok(())
    }
}

#[derive(Accounts)]
pub struct Initialize<'info> {
    #[account(init, payer = authority, space = 8 + 8 + 32 + 32 + 32 + 32 + 32 + 32 + 8 + 1, seeds = [b"head"], bump)]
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
    pub pending_new_authority: Pubkey,
    pub rotations: u64,
    pub migrated_by_successor: bool,
}

#[error_code]
pub enum HeadError {
    #[msg("Sequence must be the exact successor")]
    InvalidSequence,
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
}
