package dev.dark.extravillager;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.BlockHitResult;

/** A room door with a lock: sneak and use a shut door to turn the key, either way. */
public class HotelDoor extends DoorBlock {
    public static final BooleanProperty LOCKED = BlockStateProperties.LOCKED;

    public HotelDoor(Properties properties) {
        super(BlockSetType.OAK, properties);
        registerDefaultState(defaultBlockState().setValue(LOCKED, false));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(LOCKED);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
                                               BlockHitResult hit) {
        boolean locked = state.getValue(LOCKED);
        if (player.isSecondaryUseActive() && !state.getValue(OPEN)) {
            if (!level.isClientSide()) {
                BlockPos other = state.getValue(HALF) == DoubleBlockHalf.LOWER ? pos.above() : pos.below();
                BlockState there = level.getBlockState(other);
                level.setBlock(pos, state.setValue(LOCKED, !locked), 3);
                if (there.is(this)) {
                    level.setBlock(other, there.setValue(LOCKED, !locked), 3);
                }
                level.playSound(null, pos, SoundEvents.IRON_TRAPDOOR_CLOSE, SoundSource.BLOCKS, 0.5F, 1.8F);
                player.displayClientMessage(Component.literal(locked ? "Unlocked" : "Locked"), true);
            }
            return InteractionResult.SUCCESS;
        }
        if (locked) {
            if (!level.isClientSide()) {
                level.playSound(null, pos, SoundEvents.CHEST_LOCKED, SoundSource.BLOCKS, 0.7F, 1.0F);
                player.displayClientMessage(Component.literal("It is locked."), true);
            }
            return InteractionResult.SUCCESS;
        }
        return super.useWithoutItem(state, level, pos, player, hit);
    }
}
