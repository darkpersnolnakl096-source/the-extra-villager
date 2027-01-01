package dev.dark.extravillager;

import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

/**
 * Every person in the mod. Left alone, it potters about; given an animation name
 * it plays that, and faces exactly where the director turns it.
 */
public class ActorEntity extends PathfinderMob {
    private static final EntityDataAccessor<String> ANIM =
            SynchedEntityData.defineId(ActorEntity.class, EntityDataSerializers.STRING);
    // client side: what is playing, what played before, and since which tick
    public String anim = "", previousAnim = "";
    public int animStart, previousAnimStart;

    public ActorEntity(EntityType<? extends ActorEntity> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder attributes() {
        return PathfinderMob.createMobAttributes().add(Attributes.MAX_HEALTH, 20).add(Attributes.MOVEMENT_SPEED, 0.4);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(5, new RandomStrollGoal(this, 0.5));
        goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 8.0F));
        goalSelector.addGoal(7, new RandomLookAroundGoal(this));
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(ANIM, "");
    }

    public void play(String name) {
        entityData.set(ANIM, name);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (ANIM.equals(key) && level().isClientSide()) {
            previousAnim = anim;
            previousAnimStart = animStart;
            anim = entityData.get(ANIM);
            animStart = tickCount;
        }
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return false;
    }
}
