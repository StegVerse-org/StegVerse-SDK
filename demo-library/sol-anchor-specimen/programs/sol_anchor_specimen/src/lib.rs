use anchor_lang::prelude::*;
use anchor_lang::solana_program::hash::hash;

declare_id!("11111111111111111111111111111111");

#[program]
pub mod sol_anchor_specimen {
    use super::*;

    pub fn initialize(
        ctx: Context<Initialize>,
        seq: u64,
        head: [u8; 32],
        successor_commitment: [u8; 32],
    ) -> Result<()> {
        let state = &mut ctx.accounts.head_account;
        state.seq = seq;
        state.head = head;
        state.authority = ctx.accounts.authority.key();
        state.successor_commitment = successor_commitment;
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

    /// The break-glass path. The account binds, from initialize, a
    /// successor commitment: the SHA-256 of a post-quantum
    /// (SLH-DSA-SHA2-128s) successor public key. Anyone may present
    /// the successor public key itself; if its SHA-256 matches the
    /// commitment, the named new authority takes over and the
    /// migration stands marked. The full SLH-DSA signature over a
    /// migration statement is verified by the verifying party
    /// off-chain, the same split the anchor chains themselves use.
    pub fn migrate_by_successor(
        ctx: Context<MigrateBySuccessor>,
        successor_pubkey: Vec<u8>,
        new_authority: Pubkey,
    ) -> Result<()> {
        let state = &mut ctx.accounts.head_account;
        require!(
            hash(&successor_pubkey).to_bytes() == state.successor_commitment,
            HeadError::SuccessorPreimageMismatch
        );
        state.authority = new_authority;
        state.rotations = state.rotations.checked_add(1).unwrap();
        state.migrated_by_successor = true;
        Ok(())
    }
}

#[derive(Accounts)]
pub struct Initialize<'info> {
    #[account(init, payer = authority, space = 8 + 8 + 32 + 32 + 32 + 8 + 1, seeds = [b"head"], bump)]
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
    pub rotations: u64,
    pub migrated_by_successor: bool,
}

#[error_code]
pub enum HeadError {
    #[msg("Sequence must be the exact successor")]
    InvalidSequence,
    #[msg("Previous head does not match")]
    PreviousHeadMismatch,
    #[msg("Successor public key does not hash to the commitment")]
    SuccessorPreimageMismatch,
}
