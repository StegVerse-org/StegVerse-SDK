use anchor_lang::prelude::*;

declare_id!("11111111111111111111111111111111");

#[program]
pub mod sol_anchor_specimen {
    use super::*;

    pub fn initialize(ctx: Context<Initialize>, seq: u64, head: [u8; 32]) -> Result<()> {
        let state = &mut ctx.accounts.head_account;
        state.seq = seq;
        state.head = head;
        state.authority = ctx.accounts.authority.key();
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
}

#[derive(Accounts)]
pub struct Initialize<'info> {
    #[account(init, payer = authority, space = 8 + 8 + 32 + 32, seeds = [b"head"], bump)]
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

#[account]
pub struct ChainHead {
    pub seq: u64,
    pub head: [u8; 32],
    pub authority: Pubkey,
}

#[error_code]
pub enum HeadError {
    #[msg("Sequence must be the exact successor")]
    InvalidSequence,
    #[msg("Previous head does not match")]
    PreviousHeadMismatch,
}
