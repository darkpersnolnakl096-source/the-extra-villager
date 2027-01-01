package dev.dark.extravillager;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.BellBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.LanternBlock;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BellAttachType;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * Builds the village. Every place is given relative to the middle of the square, y = 0 being the block
 * one stands in. North is -z: the hill with the unfinished house lies there, the road comes from the south.
 */
public final class Village {
    /** house centres and the way each door faces, in the order of the residents */
    public static final int[][] HOUSES = {{-15, -8}, {-15, 4}, {-15, 16}, {15, -8}, {15, 4}, {15, 16}};
    public static final BlockPos BELL = new BlockPos(0, 2, 0);

    private final ServerLevel level;
    private final BlockPos o;
    private final List<BlockPos> placed = new ArrayList<>();
    private final Random random = new Random(7);

    private Village(ServerLevel level, BlockPos origin) {
        this.level = level;
        this.o = origin;
    }

    public static Direction doorSide(int house) {
        return HOUSES[house][0] < 0 ? Direction.EAST : Direction.WEST;
    }

    /** the spot just outside a door */
    public static BlockPos doorstep(int house) {
        return new BlockPos(HOUSES[house][0] + doorSide(house).getStepX() * 5, 0, HOUSES[house][1]);
    }

    public static void build(ServerLevel level, BlockPos origin) {
        Village v = new Village(level, origin);
        v.ground();
        for (int i = 0; i < HOUSES.length; i++) {
            v.house(HOUSES[i][0], HOUSES[i][1], doorSide(i), i % 2 == 0);
        }
        v.square();
        v.church(14, 27); // east of the road, which must stay open
        v.farm(-26, -22);
        v.hill();
        v.trees();
        // a second pass so panes and fences join up
        for (BlockPos p : v.placed) {
            BlockState s = level.getBlockState(p);
            BlockState joined = Block.updateFromNeighbourShapes(s, level, p);
            if (joined != s && !joined.isAir()) {
                level.setBlock(p, joined, 2);
            }
        }
    }

    private void set(int x, int y, int z, BlockState s) {
        BlockPos p = o.offset(x, y, z);
        level.setBlock(p, s, 2 | 16);
        if (!s.isAir()) {
            placed.add(p);
        }
    }

    private void set(int x, int y, int z, Block b) {
        set(x, y, z, b.defaultBlockState());
    }

    private void fill(int x0, int y0, int z0, int x1, int y1, int z1, Block b) {
        for (int x = x0; x <= x1; x++) {
            for (int y = y0; y <= y1; y++) {
                for (int z = z0; z <= z1; z++) {
                    set(x, y, z, b);
                }
            }
        }
    }

    private void ground() {
        for (int x = -36; x <= 36; x++) {
            for (int z = -52; z <= 46; z++) {
                for (int y = 0; y <= 18; y++) {
                    if (!level.getBlockState(o.offset(x, y, z)).isAir()) {
                        level.setBlock(o.offset(x, y, z), Blocks.AIR.defaultBlockState(), 2 | 16);
                    }
                }
                level.setBlock(o.offset(x, -1, z), Blocks.GRASS_BLOCK.defaultBlockState(), 2 | 16);
                level.setBlock(o.offset(x, -2, z), Blocks.DIRT.defaultBlockState(), 2 | 16);
                if (random.nextInt(14) == 0) {
                    set(x, 0, z, random.nextInt(8) == 0 ? Blocks.POPPY : Blocks.SHORT_GRASS);
                }
            }
        }
    }

    private void path(int x0, int z0, int x1, int z1) {
        for (int x = x0; x <= x1; x++) {
            for (int z = z0; z <= z1; z++) {
                set(x, 0, z, Blocks.AIR);
                int r = random.nextInt(10);
                set(x, -1, z, r < 6 ? Blocks.DIRT_PATH : r < 8 ? Blocks.COARSE_DIRT : Blocks.GRAVEL);
            }
        }
    }

    private BlockState stair(Block b, Direction facing) {
        return b.defaultBlockState().setValue(StairBlock.FACING, facing);
    }

    private void door(int x, int z, Direction facing) {
        BlockState d = Blocks.SPRUCE_DOOR.defaultBlockState().setValue(DoorBlock.FACING, facing.getOpposite());
        set(x, 0, z, d.setValue(DoorBlock.HALF, DoubleBlockHalf.LOWER));
        set(x, 1, z, d.setValue(DoorBlock.HALF, DoubleBlockHalf.UPPER));
    }

    private void house(int cx, int cz, Direction side, boolean dark) {
        Block wall = dark ? Blocks.SPRUCE_PLANKS : Blocks.OAK_PLANKS;
        int d = side.getStepX();
        fill(cx - 4, -1, cz - 3, cx + 4, -1, cz + 3, Blocks.COBBLESTONE);
        for (int x = -4; x <= 4; x++) {
            for (int z = -3; z <= 3; z++) {
                boolean edge = Math.abs(x) == 4 || Math.abs(z) == 3;
                boolean corner = Math.abs(x) == 4 && Math.abs(z) == 3;
                for (int y = 0; y <= 3; y++) {
                    if (edge) {
                        set(cx + x, y, cz + z, corner ? Blocks.DARK_OAK_LOG : y == 0 ? Blocks.COBBLESTONE
                                : y == 3 ? Blocks.STRIPPED_SPRUCE_LOG : wall);
                    } else {
                        set(cx + x, y, cz + z, Blocks.AIR);
                    }
                }
            }
        }
        // windows
        for (int x : new int[]{-2, 2}) {
            set(cx + x, 1, cz - 3, Blocks.GLASS_PANE);
            set(cx + x, 1, cz + 3, Blocks.GLASS_PANE);
        }
        set(cx + d * 4, 1, cz - 2, Blocks.GLASS_PANE);
        set(cx + d * 4, 1, cz + 2, Blocks.GLASS_PANE);
        door(cx + d * 4, cz, side);
        set(cx + d * 5, 2, cz - 1, Blocks.LANTERN.defaultBlockState().setValue(LanternBlock.HANGING, true));
        set(cx + d * 5, 3, cz - 1, Blocks.SPRUCE_SLAB);
        set(cx, 0, cz, Blocks.LANTERN);
        // the gabled roof, ridge running east to west
        for (int k = 0; k <= 3; k++) {
            int y = 4 + k;
            for (int x = -5; x <= 5; x++) {
                set(cx + x, y, cz - 4 + k, stair(Blocks.DARK_OAK_STAIRS, Direction.SOUTH));
                set(cx + x, y, cz + 4 - k, stair(Blocks.DARK_OAK_STAIRS, Direction.NORTH));
            }
            for (int z = -3 + k; z <= 3 - k; z++) {
                set(cx - 4, y, cz + z, wall);
                set(cx + 4, y, cz + z, wall);
            }
        }
        for (int x = -5; x <= 5; x++) {
            set(cx + x, 8, cz, Blocks.DARK_OAK_SLAB);
        }
        // path from the door to the middle road
        int from = cx + d * 5;
        path(Math.min(from, d > 0 ? -2 : 2), cz - 1, Math.max(from, d > 0 ? -2 : 2), cz + 1);
    }

    private void square() {
        path(-7, -7, 7, 7);
        path(-2, -20, 2, 46);
        fill(-1, -1, -1, 1, -1, 1, Blocks.STONE_BRICKS);
        for (int x : new int[]{-1, 1}) {
            fill(x, 0, 0, x, 2, 0, Blocks.DARK_OAK_FENCE);
        }
        fill(-1, 3, 0, 1, 3, 0, Blocks.DARK_OAK_PLANKS);
        set(0, BELL.getY(), 0, Blocks.BELL.defaultBlockState().setValue(BellBlock.ATTACHMENT, BellAttachType.CEILING));
        for (int[] c : new int[][]{{-7, -7}, {7, -7}, {-7, 7}, {7, 7}}) {
            fill(c[0], 0, c[1], c[0], 2, c[1], Blocks.SPRUCE_FENCE);
            set(c[0], 3, c[1], Blocks.LANTERN);
        }
        // the well
        fill(7, -1, -17, 11, -1, -13, Blocks.COBBLESTONE);
        for (int x = 8; x <= 10; x++) {
            for (int z = -16; z <= -14; z++) {
                boolean middle = x == 9 && z == -15;
                set(x, 0, z, middle ? Blocks.WATER : Blocks.COBBLESTONE_WALL);
            }
        }
        for (int x : new int[]{8, 10}) {
            fill(x, 1, -16, x, 2, -16, Blocks.OAK_FENCE);
            fill(x, 1, -14, x, 2, -14, Blocks.OAK_FENCE);
        }
        fill(8, 3, -16, 10, 3, -14, Blocks.SPRUCE_SLAB);
    }

    private void church(int cx, int cz) {
        fill(cx - 5, -1, cz - 2, cx + 5, -1, cz + 12, Blocks.STONE_BRICKS);
        for (int x = -5; x <= 5; x++) {
            for (int z = 0; z <= 12; z++) {
                boolean edge = Math.abs(x) == 5 || z == 0 || z == 12;
                for (int y = 0; y <= 5; y++) {
                    set(cx + x, y, cz + z, edge ? (random.nextInt(6) == 0 ? Blocks.MOSSY_STONE_BRICKS
                            : Blocks.STONE_BRICKS) : Blocks.AIR);
                }
            }
        }
        for (int z = 3; z <= 9; z += 3) {
            fill(cx - 5, 1, cz + z, cx - 5, 3, cz + z, Blocks.GLASS_PANE);
            fill(cx + 5, 1, cz + z, cx + 5, 3, cz + z, Blocks.GLASS_PANE);
        }
        for (int k = 0; k <= 5; k++) {
            for (int z = -1; z <= 13; z++) {
                set(cx - 6 + k, 5 + k, cz + z, stair(Blocks.DEEPSLATE_TILE_STAIRS, Direction.EAST));
                set(cx + 6 - k, 5 + k, cz + z, stair(Blocks.DEEPSLATE_TILE_STAIRS, Direction.WEST));
            }
            fill(cx - 5 + k, 6 + k, cz, cx + 5 - k, 6 + k, cz, Blocks.STONE_BRICKS);
            fill(cx - 5 + k, 6 + k, cz + 12, cx + 5 - k, 6 + k, cz + 12, Blocks.STONE_BRICKS);
        }
        // the tower over the door
        for (int y = 5; y <= 15; y++) {
            for (int x = -2; x <= 2; x++) {
                for (int z = -1; z <= 3; z++) {
                    boolean edge = Math.abs(x) == 2 || z == -1 || z == 3;
                    boolean open = y >= 12 && y <= 13 && Math.abs(x) < 2 && (z == -1 || z == 3);
                    set(cx + x, y, cz + z, edge && !open ? Blocks.STONE_BRICKS : Blocks.AIR);
                }
            }
        }
        for (int k = 0; k <= 2; k++) {
            fill(cx - 2 + k, 16 + k, cz - 1 + k, cx + 2 - k, 16 + k, cz + 3 - k, Blocks.DEEPSLATE_TILES);
        }
        door(cx, cz, Direction.NORTH);
        set(cx - 1, 2, cz - 1, Blocks.LANTERN);
        set(cx + 1, 2, cz - 1, Blocks.LANTERN);
        set(cx - 1, 1, cz - 1, Blocks.COBBLESTONE_WALL);
        set(cx + 1, 1, cz - 1, Blocks.COBBLESTONE_WALL);
    }

    private void farm(int cx, int cz) {
        for (int x = -6; x <= 6; x++) {
            for (int z = -5; z <= 5; z++) {
                if (Math.abs(x) == 6 || Math.abs(z) == 5) {
                    set(cx + x, 0, cz + z, Blocks.OAK_FENCE);
                } else if (x == 0) {
                    set(cx, -1, cz + z, Blocks.WATER);
                } else {
                    set(cx + x, -1, cz + z, Blocks.FARMLAND);
                    set(cx + x, 0, cz + z, Blocks.WHEAT.defaultBlockState().setValue(CropBlock.AGE, 4 + random.nextInt(4)));
                }
            }
        }
    }

    /** the hill north of the village and the house that was never finished */
    private void hill() {
        for (int x = -16; x <= 16; x++) {
            for (int z = -50; z <= -22; z++) {
                int h = height(x, z);
                for (int y = 0; y < h; y++) {
                    set(x, y, z, y == h - 1 ? Blocks.GRASS_BLOCK : Blocks.DIRT);
                }
            }
        }
        for (int z = -38; z <= -20; z++) {
            for (int x = -1; x <= 1; x++) {
                int h = height(x, z);
                set(x, h - 1, z, Blocks.DIRT_PATH);
                set(x, h, z, Blocks.AIR);
            }
        }
        int y = 7;
        fill(-4, y - 1, -46, 4, y - 1, -40, Blocks.SPRUCE_PLANKS);
        for (int x : new int[]{-4, 0, 4}) {
            fill(x, y, -46, x, y + 3, -46, Blocks.STRIPPED_OAK_LOG);
            fill(x, y, -40, x, y + (x == 4 ? 1 : 3), -40, Blocks.STRIPPED_OAK_LOG);
        }
        fill(-4, y + 4, -46, 4, y + 4, -46, Blocks.STRIPPED_OAK_LOG);
        fill(-3, y, -46, 3, y + 1, -46, Blocks.OAK_PLANKS);
        fill(-4, y, -45, -4, y + 1, -41, Blocks.OAK_PLANKS);
        fill(5, y - 1, -43, 5, y + 2, -43, Blocks.SCAFFOLDING);
        set(-2, y, -41, Blocks.CRAFTING_TABLE);
        set(2, y, -44, Blocks.LANTERN);
    }

    public static int height(int x, int z) {
        double d = Math.hypot(x / 1.25, (z + 42) * 1.0);
        return (int) Math.max(0, Math.min(7, Math.round((17 - d) * 0.8)));
    }

    private void trees() {
        int[][] at = {{-30, 30}, {-26, 12}, {-31, -2}, {-27, -36}, {-22, -46}, {22, -46}, {27, -34}, {31, -14},
                {27, 2}, {30, 20}, {-16, 34}, {-9, 41}, {10, 42}, {24, -22}, {-23, 40}, {23, 40}, {-12, -48},
                {13, -49}, {-32, -20}, {33, 13}, {-33, 18}, {-8, -28}, {10, -27}};
        for (int[] t : at) {
            int y = t[1] < -22 && Math.abs(t[0]) <= 16 ? height(t[0], t[1]) : 0;
            int h = 5 + random.nextInt(3);
            for (int dy = h - 2; dy <= h + 1; dy++) {
                int r = dy > h - 1 ? 1 : 2;
                for (int x = -r; x <= r; x++) {
                    for (int z = -r; z <= r; z++) {
                        if (Math.abs(x) + Math.abs(z) < r * 2 || random.nextBoolean()) {
                            set(t[0] + x, y + dy, t[1] + z,
                                    Blocks.DARK_OAK_LEAVES.defaultBlockState().setValue(LeavesBlock.PERSISTENT, true));
                        }
                    }
                }
            }
            fill(t[0], y, t[1], t[0], y + h - 1, t[1], Blocks.DARK_OAK_LOG);
        }
    }
}
