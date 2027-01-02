package dev.dark.extravillager;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.Function;

/** The hotel's furniture. Models, textures and blockstates come from tools/make_furniture.py. */
public final class Furniture {
    public static final Map<String, Block> BLOCKS = new LinkedHashMap<>();

    private Furniture() {
    }

    public static void register() {
        add("hotel_bed", p -> new TwoBlock(Block.box(0, 0, 0, 16, 9, 16), false, p));
        add("wardrobe", p -> new TwoBlock(Block.box(0, 0, 2, 16, 16, 16), true, p));
        add("room_table", p -> new Piece(Block.box(0, 0, 0, 16, 16, 16), p));
        add("room_chair", p -> new Piece(Block.box(3, 0, 3, 13, 9, 13), p));
        add("hotel_window", p -> new Piece(Block.box(0, 0, 6, 16, 16, 10), p));
        add("wall_clock", p -> new Piece(Block.box(2, 0, 13, 14, 15, 16), p));
        add("reception_desk", p -> new Piece(Block.box(0, 0, 1, 16, 16, 15), p));
        add("reception_desk_bell", p -> new Piece(Block.box(0, 0, 1, 16, 16, 15), p));
        add("key_rack", p -> new Piece(Block.box(1, 3, 13, 15, 14, 16), p));
        add("table_lamp", p -> new Lamp(p.lightLevel(s -> s.getValue(Lamp.LIT) ? 13 : 0)));
        add("hotel_door", p -> new HotelDoor(p));
    }

    private static void add(String name, Function<BlockBehaviour.Properties, Block> make) {
        ResourceKey<Block> key = ResourceKey.create(Registries.BLOCK, ExtraVillagerMod.id(name));
        Block block = Registry.register(BuiltInRegistries.BLOCK, key, make.apply(
                BlockBehaviour.Properties.of().setId(key).strength(2.0F).sound(SoundType.WOOD).noOcclusion()));
        ResourceKey<Item> item = ResourceKey.create(Registries.ITEM, ExtraVillagerMod.id(name));
        Registry.register(BuiltInRegistries.ITEM, item,
                new BlockItem(block, new Item.Properties().setId(item).useBlockDescriptionPrefix()));
        BLOCKS.put(name, block);
    }

    /** One block of furniture, turned to face whoever put it down. */
    public static class Piece extends Block {
        public static final EnumProperty<Direction> FACING = BlockStateProperties.HORIZONTAL_FACING;
        private final Map<Direction, VoxelShape> shapes;

        public Piece(VoxelShape north, Properties properties) {
            super(properties);
            this.shapes = Shapes.rotateHorizontal(north);
        }

        @Override
        protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
            builder.add(FACING);
        }

        @Override
        public BlockState getStateForPlacement(BlockPlaceContext context) {
            return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
            return shapes.get(state.getValue(FACING));
        }
    }

    /** Two blocks of one thing: a wardrobe stands two high, a bed lies two long. */
    public static class TwoBlock extends Block {
        public static final EnumProperty<Direction> FACING = BlockStateProperties.HORIZONTAL_FACING;
        public static final EnumProperty<DoubleBlockHalf> HALF = BlockStateProperties.DOUBLE_BLOCK_HALF;
        private final Map<Direction, VoxelShape> shapes;
        private final boolean tall;

        public TwoBlock(VoxelShape north, boolean tall, Properties properties) {
            super(properties);
            this.shapes = Shapes.rotateHorizontal(north);
            this.tall = tall;
        }

        /** Where the other half belongs. */
        private Direction toOther(BlockState state) {
            Direction d = tall ? Direction.UP : state.getValue(FACING).getOpposite();
            return state.getValue(HALF) == DoubleBlockHalf.LOWER ? d : d.getOpposite();
        }

        @Override
        protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
            builder.add(FACING, HALF);
        }

        @Override
        public BlockState getStateForPlacement(BlockPlaceContext context) {
            BlockState state = defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite())
                    .setValue(HALF, DoubleBlockHalf.LOWER);
            BlockPos other = context.getClickedPos().relative(toOther(state));
            return context.getLevel().getBlockState(other).canBeReplaced(context) ? state : null;
        }

        @Override
        public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity by, ItemStack stack) {
            level.setBlock(pos.relative(toOther(state)), state.setValue(HALF, DoubleBlockHalf.UPPER), 3);
        }

        @Override
        protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos,
                                         Direction side, BlockPos neighbour, BlockState there, RandomSource random) {
            if (side == toOther(state) && !there.is(this)) {
                return Blocks.AIR.defaultBlockState();
            }
            return super.updateShape(state, level, ticks, pos, side, neighbour, there, random);
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
            return shapes.get(state.getValue(FACING));
        }
    }

    /** Right-click turns it on and off. */
    public static class Lamp extends Piece {
        public static final BooleanProperty LIT = BlockStateProperties.LIT;

        public Lamp(Properties properties) {
            super(Block.box(4, 0, 4, 12, 15, 12), properties);
            registerDefaultState(defaultBlockState().setValue(LIT, true));
        }

        @Override
        protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
            super.createBlockStateDefinition(builder);
            builder.add(LIT);
        }

        @Override
        protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
                                                   BlockHitResult hit) {
            if (!level.isClientSide()) {
                level.setBlock(pos, state.cycle(LIT), 3);
                level.playSound(null, pos, SoundEvents.LEVER_CLICK, SoundSource.BLOCKS, 0.4F, 0.8F);
            }
            return InteractionResult.SUCCESS;
        }
    }
}
