package dev.dark.extravillager;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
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

    /** A thing lying about rather than a person: it stays put and cannot be shoved or broken. */
    public boolean isEvidence() {
        return BuiltInRegistries.ENTITY_TYPE.getKey(getType()).getPath().startsWith("ev_");
    }

    @Override
    public boolean isPushable() {
        return !isEvidence() && super.isPushable();
    }

    @Override
    protected void pushEntities() {
        if (!isEvidence()) {
            super.pushEntities();
        }
    }

    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
        if (isEvidence() && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return false;
        }
        return super.hurtServer(level, source, amount);
    }

    @Override
    protected void registerGoals() {
        if (isEvidence()) {
            return;
        }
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
