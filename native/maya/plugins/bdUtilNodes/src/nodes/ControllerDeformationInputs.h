#pragma once

#include "bdUtilNodes/attributes/Double3Attribute.h"
#include "bdUtilNodes/attributes/QuaternionAttribute.h"
#include "bdUtilNodes/attributes/RotateAttribute.h"

#include <algorithm>
#include <array>
#include <cmath>

#include <maya/MAngle.h>
#include <maya/MCacheSchema.h>
#include <maya/MDataBlock.h>
#include <maya/MDataHandle.h>
#include <maya/MEvaluationNode.h>
#include <maya/MFnEnumAttribute.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MFnUnitAttribute.h>
#include <maya/MMatrix.h>
#include <maya/MPlug.h>
#include <maya/MQuaternion.h>

namespace bdUtilNodes::fixedCube {

struct CompoundDeformInputs {
    static constexpr unsigned int compoundInput = 1;
    static constexpr unsigned int orderInput = 0x20;
    static constexpr unsigned int inputMask = 0x3F;
    static constexpr unsigned int unknown = 0x40;
    static constexpr unsigned int generationStep = 0x80;

    MObject compound;
    std::array<MObject, 4> children;
    MObject order;

    MStatus createScale() {
        kind_ = Kind::scale;
        MFnNumericAttribute numericFn;
        const auto status = bd_util_nodes::createDouble3Attribute(numericFn, compound, children[0], children[1],
            children[2], "deformScale", "deformScale", "deformScaleX", "deformScaleX", "deformScaleY",
            "deformScaleY", "deformScaleZ", "deformScaleZ", 1.0);
        return status ? configure() : status;
    }

    MStatus createQuat() {
        kind_ = Kind::quat;
        MFnNumericAttribute numericFn;
        const auto status = bd_util_nodes::createQuaternionAttribute(numericFn, compound, children[0], children[1],
            children[2], children[3], "deformQuat", "deformQuat", "deformQuatX", "deformQuatX",
            "deformQuatY", "deformQuatY", "deformQuatZ", "deformQuatZ", "deformQuatW", "deformQuatW");
        return status ? configure() : status;
    }

    MStatus createEuler() {
        kind_ = Kind::euler;
        MFnNumericAttribute numericFn;
        MFnUnitAttribute unitFn;
        MStatus status = bd_util_nodes::createRotateAttribute(numericFn, unitFn, compound, children[0], children[1],
            children[2], "deformRotate", "deformRotate", "deformRotateX", "deformRotateX",
            "deformRotateY", "deformRotateY", "deformRotateZ", "deformRotateZ");
        if (!status) return status;
        MFnEnumAttribute enumFn;
        status = bd_util_nodes::createRotateOrderAttribute(enumFn, order, "deformRotateOrder", "deformRotateOrder");
        return status ? configure() : status;
    }

    bool contains(const MObject& attribute) const {
        return attribute == compound || attribute == children[0] || attribute == children[1] ||
            attribute == children[2] || (!children[3].isNull() && attribute == children[3]) ||
            (isEuler() && attribute == order);
    }

    unsigned int connectedInputs(const MObject& node) const {
        unsigned int inputs = 0;
        if (MPlug(node, compound).isDestination()) inputs = compoundInput;
        else {
            for (unsigned int axis = 0; axis < children.size(); ++axis)
                if (!children[axis].isNull() && MPlug(node, children[axis]).isDestination()) inputs |= 2U << axis;
        }
        if (isEuler() && MPlug(node, order).isDestination()) inputs |= orderInput;
        return inputs;
    }

    void configureCache(unsigned int inputs, MCacheSchema& schema) const {
        const auto add = [&](const MObject& attribute) {
            const auto status = schema.add(attribute);
            if (!status) status.perror("Could not cache controller deformation rotation input");
        };
        if (inputs & compoundInput) add(compound);
        else {
            for (unsigned int axis = 0; axis < children.size(); ++axis)
                if (inputs & (2U << axis)) add(children[axis]);
        }
        if (inputs & orderInput) add(order);
    }

    bool isDirty(const MEvaluationNode& evaluation) const {
        for (const auto& attribute : {compound, children[0], children[1], children[2], children[3], order}) {
            if (attribute.isNull()) continue;
            MStatus status;
            if (evaluation.dirtyPlugExists(attribute, &status) || !status) return true;
        }
        return false;
    }

    static MMatrix quaternionMatrix(MDataHandle data) {
        const auto& q = data.asDouble4();
        return quaternionMatrix(q);
    }

    MMatrix matrixValue(MDataHandle data) const {
        if (isScale()) return scaleMatrix(data.asDouble3());
        return quaternionMatrix(data);
    }

    bool readEvaluated(MDataBlock& block, unsigned int inputs, MMatrix& matrix) const {
        MStatus status;
        if (!isEuler()) {
            if (!(inputs & compoundInput) || !block.isClean(compound, &status) || !status) return false;
            const auto data = block.inputValue(compound, &status);
            if (!status) return false;
            matrix = matrixValue(data);
            return true;
        }

        if (!block.isClean(order, &status) || !status) return false;
        if (inputs & compoundInput) {
            if (!block.isClean(compound, &status) || !status) return false;
            auto angles = block.inputValue(compound, &status);
            if (!status) return false;
            const auto orderData = block.inputValue(order, &status);
            if (!status) return false;
            matrix = readEulerHandle(angles, orderData.asShort());
            return true;
        }

        double angles[3];
        for (unsigned int axis = 0; axis < 3; ++axis)
            if (!block.isClean(children[axis], &status) || !status) return false;
        for (unsigned int axis = 0; axis < 3; ++axis) {
            const auto angle = block.inputValue(children[axis], &status);
            if (!status) return false;
            angles[axis] = angle.asAngle().asRadians();
        }
        const auto orderData = block.inputValue(order, &status);
        if (!status) return false;
        matrix = eulerMatrix(angles, orderData.asShort());
        return true;
    }

    bool readPlug(const MObject& node, unsigned int inputs, MMatrix& matrix) const {
        MStatus status;
        if (!isEuler() && inputs && !(inputs & compoundInput)) {
            if (isScale()) {
                double scale[3];
                if (!readNumericChildren(node, scale)) return false;
                matrix = scaleMatrix(scale);
            } else {
                double q[4];
                if (!readNumericChildren(node, q)) return false;
                matrix = quaternionMatrix(q);
            }
            return true;
        }
        if (!isEuler() || (inputs & compoundInput)) {
            MPlug plug(node, compound);
            auto data = plug.asMDataHandle(&status);
            if (!status) return false;
            if (isEuler()) {
                const auto orderValue = MPlug(node, order).asShort(&status);
                if (status) matrix = readEulerHandle(data, orderValue);
            } else {
                matrix = matrixValue(data);
            }
            plug.destructHandle(data);
            return status;
        }
        double angles[3];
        for (unsigned int axis = 0; axis < 3; ++axis) {
            angles[axis] = MPlug(node, children[axis]).asMAngle(&status).asRadians();
            if (!status) return false;
        }
        const auto orderValue = MPlug(node, order).asShort(&status);
        if (!status) return false;
        matrix = eulerMatrix(angles, orderValue);
        return true;
    }

private:
    enum class Kind { scale, quat, euler };
    Kind kind_ = Kind::scale;

    bool isEuler() const { return kind_ == Kind::euler; }
    bool isScale() const { return kind_ == Kind::scale; }

    template<std::size_t Count>
    bool readNumericChildren(const MObject& node, double (&values)[Count]) const {
        MStatus status;
        for (unsigned int axis = 0; axis < Count; ++axis) {
            values[axis] = MPlug(node, children[axis]).asDouble(&status);
            if (!status) return false;
        }
        return true;
    }

    static MMatrix scaleMatrix(const double (&scale)[3]) {
        MMatrix matrix;
        for (unsigned int axis = 0; axis < 3; ++axis)
            matrix[axis][axis] = std::isfinite(scale[axis]) ? scale[axis] : 1.0;
        return matrix;
    }

    static MMatrix quaternionMatrix(const double (&q)[4]) {
        if (!std::isfinite(q[0]) || !std::isfinite(q[1]) || !std::isfinite(q[2]) || !std::isfinite(q[3]))
            return MMatrix::identity;

        const auto largest = std::max({std::abs(q[0]), std::abs(q[1]), std::abs(q[2]), std::abs(q[3])});
        if (largest == 0.0) return MMatrix::identity;
        // 極端な倍率でも、正規化で桁あふれや桁落ちが起きない範囲に揃える。
        MQuaternion value(q);
        if (largest < 0.5 || largest > 1.0)
            value = MQuaternion(q[0] / largest, q[1] / largest, q[2] / largest, q[3] / largest);
        return value.normalizeIt().asMatrix();
    }

    MStatus configure() const {
        for (const auto& attribute : {compound, children[0], children[1], children[2], children[3], order}) {
            if (attribute.isNull()) continue;
            MStatus status;
            MFnAttribute fn(attribute, &status);
            if (!status) return status;
            for (const auto flag : {fn.setKeyable(false), fn.setInternal(true), fn.setAffectsWorldSpace(true)})
                if (!flag) return flag;
        }
        return MS::kSuccess;
    }

    MMatrix readEulerHandle(MDataHandle data, short orderValue) const {
        double angles[3];
        for (unsigned int axis = 0; axis < 3; ++axis)
            angles[axis] = data.child(children[axis]).asAngle().asRadians();
        return eulerMatrix(angles, orderValue);
    }

    static MMatrix eulerMatrix(const double (&angles)[3], short orderValue) {
        MEulerRotation::RotationOrder rotationOrder = MEulerRotation::kXYZ;
        bd_util_nodes::toEulerRotationOrder(orderValue, rotationOrder);
        const auto radians = [&](unsigned int axis) { return std::isfinite(angles[axis]) ? angles[axis] : 0.0; };
        return MEulerRotation(radians(0), radians(1), radians(2), rotationOrder).asMatrix();
    }
};

}
